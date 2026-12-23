"""M60: controlled execution and comparison of scientific evidence.

The engine invokes an explicitly supplied Python executor; it never evaluates
manifest text or launches shell commands. Execution records are observations,
not authenticated attestations or scientific proofs. A matching result is a
candidate for review and does not promote a claim in the M57/M58 registry.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Callable

from m55_attestation import Run, manifest_id


class ReproductionError(ValueError):
    """Invalid reproduction request or inconsistent recorded state."""


@dataclass(frozen=True)
class ExecutionRecord:
    run_id: str
    claim_id: str
    manifest: str
    input_digest: str
    output_digest: str | None
    status: str
    detail: str
    replicate: int


@dataclass(frozen=True)
class ReproductionReport:
    claim_id: str
    manifest: str
    input_digest: str
    expected_output_digest: str
    records: tuple[ExecutionRecord, ...]
    status: str
    recommendation: str
    registry_status: str | None


def digest(data: bytes) -> str:
    if not isinstance(data, bytes):
        raise TypeError("artifact content must be bytes")
    return hashlib.sha256(data).hexdigest()


class EvidenceReproductionEngine:
    """Run an injected deterministic experiment executor and preserve results.

    executor(input_bytes, manifest) -> output_bytes. The executor is supplied
    by the caller so deployments can explicitly control the experiment runtime.
    This module does not claim to authenticate the executor or its environment.
    """

    def __init__(self, path):
        self.path = str(Path(path))
        self._db = sqlite3.connect(self.path)
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS reproduction_runs (
                sequence INTEGER PRIMARY KEY,
                run_id TEXT NOT NULL UNIQUE,
                claim_id TEXT NOT NULL,
                manifest TEXT NOT NULL,
                input_digest TEXT NOT NULL,
                output_digest TEXT,
                status TEXT NOT NULL,
                detail TEXT NOT NULL,
                replicate INTEGER NOT NULL,
                record_json TEXT NOT NULL
            )
        """)
        self._db.executescript("""
            CREATE TRIGGER IF NOT EXISTS reproduction_runs_no_update
            BEFORE UPDATE ON reproduction_runs BEGIN
                SELECT RAISE(ABORT, 'reproduction records are append-only');
            END;
            CREATE TRIGGER IF NOT EXISTS reproduction_runs_no_delete
            BEFORE DELETE ON reproduction_runs BEGIN
                SELECT RAISE(ABORT, 'reproduction records are append-only');
            END;
        """)
        self._db.commit()

    def close(self):
        self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def history(self, claim_id):
        rows = self._db.execute(
            "SELECT record_json FROM reproduction_runs WHERE claim_id=? ORDER BY sequence",
            (claim_id,),
        ).fetchall()
        return tuple(ExecutionRecord(**json.loads(row[0])) for row in rows)

    def _append(self, record):
        encoded = json.dumps(asdict(record), sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False)
        with self._db:
            sequence = self._db.execute(
                "SELECT COALESCE(MAX(sequence), 0) + 1 FROM reproduction_runs"
            ).fetchone()[0]
            self._db.execute(
                """INSERT INTO reproduction_runs
                   (sequence, run_id, claim_id, manifest, input_digest, output_digest,
                    status, detail, replicate, record_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (sequence, record.run_id, record.claim_id, record.manifest,
                 record.input_digest, record.output_digest, record.status,
                 record.detail, record.replicate, encoded),
            )

    def reproduce(self, manifest, input_bytes: bytes, executor: Callable,
                  *, replicates=2, registry=None, provenance=None,
                  session_id=None):
        required = ("claim", "scope", "input_digest", "expected_output_digest")
        if not isinstance(manifest, dict) or not all(
                isinstance(manifest.get(key), str) and manifest[key].strip()
                for key in required):
            raise ReproductionError("manifest is missing required fields")
        if not isinstance(input_bytes, bytes):
            raise ReproductionError("input_bytes must be bytes")
        if not callable(executor):
            raise ReproductionError("executor must be callable")
        if isinstance(replicates, bool) or not isinstance(replicates, int) or not 1 <= replicates <= 100:
            raise ReproductionError("replicates must be an integer from 1 to 100")

        input_hash = digest(input_bytes)
        if input_hash != manifest["input_digest"]:
            raise ReproductionError("input artifact digest does not match manifest")
        mid = manifest_id(manifest)
        claim_id = manifest["claim"]
        prior = self._db.execute(
            "SELECT COALESCE(MAX(sequence), 0) FROM reproduction_runs"
        ).fetchone()[0]
        records = []

        if provenance is not None:
            if session_id is None:
                raise ReproductionError("session_id is required with provenance graph")
            session = provenance.node(session_id)
            if session["kind"] != "SESSION":
                raise ReproductionError("session_id must identify a SESSION node")

        for index in range(1, replicates + 1):
            output_hash, status, detail = None, "FAILED", ""
            try:
                output = executor(input_bytes, dict(manifest))
                if not isinstance(output, bytes):
                    raise TypeError("executor must return bytes")
                output_hash = digest(output)
                if output_hash == manifest["expected_output_digest"]:
                    status, detail = "MATCH", "output digest matches manifest"
                else:
                    status, detail = "MISMATCH", "output digest differs from manifest"
            except Exception as exc:
                detail = f"executor raised {type(exc).__name__}: {exc}"[:1000]

            sequence = prior + index
            record = ExecutionRecord(
                run_id=f"m60-{sequence}-{mid[:12]}",
                claim_id=claim_id, manifest=mid, input_digest=input_hash,
                output_digest=output_hash, status=status, detail=detail,
                replicate=index,
            )
            self._append(record)
            records.append(record)

            if provenance is not None:
                experiment_id = f"{record.run_id}-experiment"
                artifact_id = f"{record.run_id}-output"
                provenance.add_node(
                    experiment_id, "EXPERIMENT", session_id=session_id,
                    metadata={"claim_id": claim_id, "manifest": mid,
                              "replicate": index, "status": status},
                )
                provenance.add_node(
                    artifact_id, "ARTIFACT", session_id=session_id,
                    metadata={"digest": output_hash, "role": "reproduction_output",
                              "status": status},
                )
                provenance.add_edge(experiment_id, artifact_id, "GENERATED")

        all_match = len(records) == replicates and all(r.status == "MATCH" for r in records)
        overall = "MATCHED_CANDIDATE" if all_match else (
            "MISMATCHED" if any(r.status == "MISMATCH" for r in records) else "FAILED"
        )
        current_status = registry.status(claim_id) if registry is not None else None
        recommendation = "SUBMIT_FOR_INDEPENDENT_REVIEW" if all_match else "DO_NOT_PROMOTE"
        return ReproductionReport(
            claim_id=claim_id, manifest=mid, input_digest=input_hash,
            expected_output_digest=manifest["expected_output_digest"],
            records=tuple(records), status=overall,
            recommendation=recommendation, registry_status=current_status,
        )
