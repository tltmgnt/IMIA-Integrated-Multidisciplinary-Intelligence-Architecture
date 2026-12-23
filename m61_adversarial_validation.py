"""M61: multi-implementation reproduction and adversarial challenge review.

Executor and environment labels are caller declarations, not authenticated
identity or proof of independence. A passing challenge is a candidate for
independent human review; it never promotes a scientific claim.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Callable


class ValidationError(ValueError):
    """Invalid challenge or validation configuration."""


def digest(data: bytes) -> str:
    if not isinstance(data, bytes):
        raise TypeError("artifact content must be bytes")
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Challenge:
    challenge_id: str
    category: str
    rationale: str
    input_bytes: bytes
    expected_output_digest: str


@dataclass(frozen=True)
class Implementation:
    implementation_id: str
    environment_id: str
    executor: Callable


@dataclass(frozen=True)
class ChallengeResult:
    claim_id: str
    manifest_id: str
    challenge_id: str
    category: str
    implementation_id: str
    environment_id: str
    input_digest: str
    output_digest: str | None
    status: str
    detail: str


@dataclass(frozen=True)
class ValidationReport:
    claim_id: str
    manifest_id: str
    status: str
    recommendation: str
    independent_candidate: bool
    results: tuple[ChallengeResult, ...]
    discrepancies: tuple[str, ...]


class AdversarialValidationEngine:
    """Run declared implementations against explicit challenge fixtures.

    Each executor follows executor(input_bytes, manifest) -> output_bytes.
    Challenge expected digests must be specified by the experiment designer;
    this engine does not infer scientifically correct behavior under a
    perturbation.
    """

    def __init__(self, path):
        self.path = str(Path(path))
        self._db = sqlite3.connect(self.path)
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS challenge_results (
                sequence INTEGER PRIMARY KEY,
                result_json TEXT NOT NULL
            )
        """)
        self._db.executescript("""
            CREATE TRIGGER IF NOT EXISTS challenge_results_no_update
            BEFORE UPDATE ON challenge_results BEGIN
                SELECT RAISE(ABORT, 'challenge results are append-only');
            END;
            CREATE TRIGGER IF NOT EXISTS challenge_results_no_delete
            BEFORE DELETE ON challenge_results BEGIN
                SELECT RAISE(ABORT, 'challenge results are append-only');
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
            "SELECT result_json FROM challenge_results ORDER BY sequence"
        ).fetchall()
        return tuple(
            ChallengeResult(**json.loads(row[0])) for row in rows
            if json.loads(row[0])["claim_id"] == claim_id
        )

    def _append(self, result):
        encoded = json.dumps(asdict(result), sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False)
        with self._db:
            sequence = self._db.execute(
                "SELECT COALESCE(MAX(sequence), 0) + 1 FROM challenge_results"
            ).fetchone()[0]
            self._db.execute(
                "INSERT INTO challenge_results(sequence, result_json) VALUES (?, ?)",
                (sequence, encoded),
            )

    def validate(self, claim_id, manifest, implementations, challenges,
                 *, provenance=None, session_id=None):
        if not isinstance(claim_id, str) or not claim_id.strip():
            raise ValidationError("claim_id must be non-empty")
        if not isinstance(manifest, dict) or not manifest:
            raise ValidationError("manifest must be a non-empty dictionary")
        if not isinstance(implementations, (list, tuple)) or len(implementations) < 2:
            raise ValidationError("at least two implementations are required")
        if not all(isinstance(item, Implementation)
                   and item.implementation_id.strip()
                   and item.environment_id.strip()
                   and callable(item.executor) for item in implementations):
            raise ValidationError("invalid implementation declaration")
        if not isinstance(challenges, (list, tuple)) or not challenges:
            raise ValidationError("at least one challenge is required")
        if not all(isinstance(item, Challenge) and item.challenge_id.strip()
                   and item.category.strip() and item.rationale.strip()
                   and isinstance(item.input_bytes, bytes)
                   and len(item.expected_output_digest) == 64
                   for item in challenges):
            raise ValidationError("invalid challenge record")
        if len({c.challenge_id for c in challenges}) != len(challenges):
            raise ValidationError("challenge IDs must be unique")

        # Distinct declared implementation and environment labels are only a
        # candidate-independence check; labels are not authenticated.
        independent_candidate = (
            len({i.implementation_id for i in implementations}) >= 2
            and len({i.environment_id for i in implementations}) >= 2
        )
        if provenance is not None:
            if session_id is None or provenance.node(session_id)["kind"] != "SESSION":
                raise ValidationError("an existing SESSION node is required")

        from m55_attestation import manifest_id
        mid = manifest_id(manifest)
        results = []
        discrepancies = []
        grouped_outputs = {}

        for challenge in challenges:
            input_hash = digest(challenge.input_bytes)
            for implementation in implementations:
                output_hash, status, detail = None, "FAILED", ""
                try:
                    output = implementation.executor(challenge.input_bytes, dict(manifest))
                    if not isinstance(output, bytes):
                        raise TypeError("executor must return bytes")
                    output_hash = digest(output)
                    if output_hash == challenge.expected_output_digest:
                        status, detail = "MATCH", "matches challenge-specific expected digest"
                    else:
                        status, detail = "MISMATCH", "differs from challenge-specific expected digest"
                except Exception as exc:
                    detail = f"executor raised {type(exc).__name__}: {exc}"[:1000]

                result = ChallengeResult(
                    claim_id=claim_id, manifest_id=mid,
                    challenge_id=challenge.challenge_id, category=challenge.category,
                    implementation_id=implementation.implementation_id,
                    environment_id=implementation.environment_id,
                    input_digest=input_hash, output_digest=output_hash,
                    status=status, detail=detail,
                )
                self._append(result)
                results.append(result)
                grouped_outputs.setdefault(challenge.challenge_id, []).append(output_hash)

                if provenance is not None:
                    run_node = f"m61-{claim_id}-{challenge.challenge_id}-{implementation.implementation_id}"
                    artifact_node = f"{run_node}-artifact"
                    provenance.add_node(
                        run_node, "EXPERIMENT", session_id=session_id,
                        metadata={"manifest": mid, "challenge": challenge.challenge_id,
                                  "implementation": implementation.implementation_id,
                                  "environment": implementation.environment_id,
                                  "status": status},
                    )
                    provenance.add_node(
                        artifact_node, "ARTIFACT", session_id=session_id,
                        metadata={"digest": output_hash, "role": "challenge_output"},
                    )
                    provenance.add_edge(run_node, artifact_node, "GENERATED")

        for challenge_id, outputs in grouped_outputs.items():
            known = {value for value in outputs if value is not None}
            if len(known) > 1:
                discrepancies.append(
                    f"{challenge_id}: implementations produced different output digests"
                )
        failed = any(result.status != "MATCH" for result in results)
        if failed or discrepancies:
            status = "ADVERSARIAL_FAILURE"
            recommendation = "REJECT_OR_INVESTIGATE"
        elif not independent_candidate:
            status = "MATCHED_NOT_INDEPENDENT"
            recommendation = "DO_NOT_CLAIM_INDEPENDENT_REPRODUCTION"
        else:
            status = "CHALLENGES_PASSED_CANDIDATE"
            recommendation = "SUBMIT_FOR_INDEPENDENT_HUMAN_REVIEW"

        return ValidationReport(
            claim_id=claim_id, manifest_id=mid, status=status,
            recommendation=recommendation,
            independent_candidate=independent_candidate,
            results=tuple(results), discrepancies=tuple(discrepancies),
        )
