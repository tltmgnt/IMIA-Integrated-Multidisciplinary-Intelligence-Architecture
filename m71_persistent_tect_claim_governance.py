"""M71: persistent TECT-governed claim lifecycle over reproduction evidence.

M71 composes M55/M56 reproduction review, M57 lifecycle, M58 durable ledger,
and M59 provenance. TECT records are explicit caller-supplied review data, not
cryptographic attestations. The strongest state this module records is scoped
acceptance following the declared gates; it is not proof of universal truth.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any, Mapping

from m55_attestation import Run, manifest_id
from m56_reproduction_review import Review
from m57_claim_lifecycle import Claim
from m58_persistent_knowledge_ledger import PersistentRegistry
from m59_evidence_provenance_graph import EvidenceProvenanceGraph


class GovernanceError(ValueError):
    """Invalid claim-governance operation."""


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def _hash_event(sequence: int, kind: str, payload: str, previous: str) -> str:
    return hashlib.sha256(_canonical({
        "sequence": sequence, "kind": kind, "payload": json.loads(payload),
        "previous_hash": previous,
    }).encode("utf-8")).hexdigest()


class PersistentTECTClaimGovernance:
    """Persistent claim governance with separate lifecycle and TECT decisions.

    register_claim(claim_id, manifest, dependencies=[])
    submit_reproduction(claim_id, manifest, runs, review, provenance_refs=[])
    authorize(claim_id, tect_assurance)
    reject(claim_id, reason, reviewer_ref)
    revoke(identifier, reason)
    status(claim_id), history(claim_id), verify()

    A claim is ACCEPTED_WITHIN_SCOPE only when M58 reports
    REVIEWED_CANDIDATE and a complete TECT assurance record passes. Otherwise
    the state remains candidate, blocked, rejected, or revoked.
    """

    def __init__(self, database_path: str | Path):
        self.path = str(Path(database_path))
        self.registry = PersistentRegistry(self.path)
        self.provenance = EvidenceProvenanceGraph(self.path)
        self._db = sqlite3.connect(self.path)
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript("""
            CREATE TABLE IF NOT EXISTS m71_claim_metadata (
                claim_id TEXT PRIMARY KEY,
                manifest_json TEXT NOT NULL,
                session_id TEXT NOT NULL UNIQUE
            );
            CREATE TABLE IF NOT EXISTS m71_events (
                sequence INTEGER PRIMARY KEY,
                claim_id TEXT NOT NULL,
                kind TEXT NOT NULL,
                payload TEXT NOT NULL,
                previous_hash TEXT NOT NULL,
                event_hash TEXT NOT NULL UNIQUE
            );
            CREATE TRIGGER IF NOT EXISTS m71_events_no_update
            BEFORE UPDATE ON m71_events BEGIN
                SELECT RAISE(ABORT, 'M71 events are append-only');
            END;
            CREATE TRIGGER IF NOT EXISTS m71_events_no_delete
            BEFORE DELETE ON m71_events BEGIN
                SELECT RAISE(ABORT, 'M71 events are append-only');
            END;
        """)
        self._db.commit()
        self.verify()

    def close(self) -> None:
        self._db.close()
        self.provenance.close()
        self.registry.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def register_claim(self, claim_id: str, manifest: Mapping[str, Any],
                       dependencies=()) -> dict[str, Any]:
        if not isinstance(claim_id, str) or not claim_id.strip():
            raise GovernanceError("claim_id must be non-empty")
        if not isinstance(manifest, Mapping):
            raise GovernanceError("manifest must be a mapping")
        manifest_data = dict(manifest)
        mid = manifest_id(manifest_data)
        required = ("claim", "scope", "input_digest", "expected_output_digest")
        if not all(isinstance(manifest_data.get(k), str) and manifest_data[k].strip()
                   for k in required):
            raise GovernanceError("manifest is missing required M55 fields")
        deps = tuple(dependencies)
        session_id = "m71-session-" + claim_id
        self.registry.register(Claim(claim_id, mid, deps))
        self.provenance.add_node(session_id, "SESSION", metadata={"milestone": "M71"})
        self.provenance.add_node(
            "m71-claim-" + claim_id, "CLAIM", session_id=session_id,
            metadata={"claim_id": claim_id, "manifest_id": mid},
        )
        self.provenance.add_edge(session_id, "m71-claim-" + claim_id, "IN_SESSION")
        with self._db:
            self._db.execute(
                "INSERT INTO m71_claim_metadata VALUES(?,?,?)",
                (claim_id, _canonical(manifest_data), session_id),
            )
        self._append(claim_id, "REGISTERED", {
            "manifest_id": mid, "dependencies": list(deps),
        })
        return {"claim_id": claim_id, "manifest_id": mid, "status": "PROPOSED"}

    def submit_reproduction(self, claim_id: str, manifest: Mapping[str, Any],
                            runs, review: Review, provenance_refs=()) -> dict[str, Any]:
        self._claim_metadata(claim_id)
        manifest_data = dict(manifest)
        mid = manifest_id(manifest_data)
        self.registry.submit(claim_id, manifest_data, list(runs), review)
        lifecycle_status = self.registry.status(claim_id)
        run_decision = {
            "manifest_id": mid,
            "lifecycle_status": lifecycle_status,
            "run_count": len(runs) if isinstance(runs, (list, tuple)) else None,
            "reviewer": review.reviewer if isinstance(review, Review) else None,
            "provenance_refs": list(provenance_refs),
        }
        session_id = self._claim_metadata(claim_id)["session_id"]
        node_id = "m71-reproduction-" + str(self._next_sequence()) + "-" + claim_id
        self.provenance.add_node(
            node_id, "ARTIFACT", session_id=session_id,
            metadata=run_decision,
        )
        self.provenance.add_edge("m71-claim-" + claim_id, node_id, "REPRODUCES")
        self._append(claim_id, "REPRODUCTION_SUBMITTED", run_decision)
        return {"claim_id": claim_id, "lifecycle_status": lifecycle_status,
                "tect_status": "PENDING", "reproduction": run_decision}

    def authorize(self, claim_id: str,
                  tect_assurance: Mapping[str, Any]) -> dict[str, Any]:
        metadata = self._claim_metadata(claim_id)
        lifecycle = self.registry.status(claim_id)
        valid = self._tect_authorized(tect_assurance)
        if lifecycle != "REVIEWED_CANDIDATE":
            valid = False
            reason = "M55/M56/M57/M58 reproduction lifecycle is not REVIEWED_CANDIDATE"
        elif not valid:
            reason = "TECT assurance record failed the required fields"
        else:
            reason = "scoped TECT assurance gate passed"
        decision = "ACCEPTED_WITHIN_SCOPE" if valid else "BLOCKED"
        payload = {
            "decision": decision,
            "reason": reason,
            "lifecycle_status": lifecycle,
            "tect_assurance": dict(tect_assurance) if isinstance(tect_assurance, Mapping) else {},
        }
        self._append(claim_id, "TECT_DECISION", payload)
        node_id = "m71-decision-" + str(self._next_sequence()) + "-" + claim_id
        self.provenance.add_node(
            node_id, "DECISION", session_id=metadata["session_id"],
            metadata=payload,
        )
        self.provenance.add_edge("m71-claim-" + claim_id, node_id, "DECIDED")
        return payload

    def reject(self, claim_id: str, reason: str, reviewer_ref: str) -> dict[str, Any]:
        self._claim_metadata(claim_id)
        if not isinstance(reason, str) or not reason.strip():
            raise GovernanceError("rejection reason is required")
        if not isinstance(reviewer_ref, str) or not reviewer_ref.strip():
            raise GovernanceError("reviewer_ref is required")
        payload = {"decision": "REJECTED", "reason": reason,
                   "reviewer_ref": reviewer_ref}
        self._append(claim_id, "REJECTION", payload)
        return payload

    def revoke(self, identifier: str, reason: str) -> dict[str, Any]:
        if not isinstance(reason, str) or not reason.strip():
            raise GovernanceError("revocation reason is required")
        self.registry.revoke(identifier)
        payload = {"identifier": identifier, "reason": reason}
        self._append("*", "REVOCATION", payload)
        return payload

    def status(self, claim_id: str) -> str:
        self._claim_metadata(claim_id)
        lifecycle = self.registry.status(claim_id)
        if lifecycle == "REVOKED":
            return "REVOKED"
        if lifecycle == "BLOCKED":
            return "BLOCKED"
        events = self.history(claim_id)
        decisions = [e["payload"] for e in events if e["kind"] == "TECT_DECISION"]
        if decisions:
            latest = decisions[-1]["decision"]
            if latest == "ACCEPTED_WITHIN_SCOPE":
                return latest
            if latest == "BLOCKED":
                return "BLOCKED"
        rejections = [e for e in events if e["kind"] == "REJECTION"]
        if rejections:
            return "REJECTED"
        return lifecycle

    def history(self, claim_id: str) -> list[dict[str, Any]]:
        self._claim_metadata(claim_id)
        rows = self._db.execute(
            "SELECT sequence,kind,payload,previous_hash,event_hash FROM m71_events "
            "WHERE claim_id IN (?, '*') ORDER BY sequence", (claim_id,),
        ).fetchall()
        return [{
            "sequence": row[0], "kind": row[1], "payload": json.loads(row[2]),
            "previous_hash": row[3], "event_hash": row[4],
        } for row in rows]

    def verify(self) -> bool:
        previous = "0" * 64
        rows = self._db.execute(
            "SELECT sequence,claim_id,kind,payload,previous_hash,event_hash "
            "FROM m71_events ORDER BY sequence"
        ).fetchall()
        for expected, row in enumerate(rows, 1):
            sequence, _, kind, payload, previous_hash, stored = row
            if sequence != expected or previous_hash != previous:
                raise GovernanceError("M71 event sequence or previous hash mismatch")
            if _canonical(json.loads(payload)) != payload:
                raise GovernanceError("M71 event payload is not canonical")
            calculated = _hash_event(sequence, kind, payload, previous_hash)
            if calculated != stored:
                raise GovernanceError("M71 event hash mismatch")
            previous = stored
        self.registry.verify()
        self.provenance.verify()
        return True

    def _append(self, claim_id: str, kind: str, payload: Mapping[str, Any]) -> None:
        payload_json = _canonical(dict(payload))
        with self._db:
            row = self._db.execute(
                "SELECT sequence,event_hash FROM m71_events ORDER BY sequence DESC LIMIT 1"
            ).fetchone()
            sequence = row[0] + 1 if row else 1
            previous = row[1] if row else "0" * 64
            digest = _hash_event(sequence, kind, payload_json, previous)
            self._db.execute(
                "INSERT INTO m71_events VALUES(?,?,?,?,?,?)",
                (sequence, claim_id, kind, payload_json, previous, digest),
            )

    def _claim_metadata(self, claim_id: str) -> dict[str, Any]:
        row = self._db.execute(
            "SELECT manifest_json,session_id FROM m71_claim_metadata WHERE claim_id=?",
            (claim_id,),
        ).fetchone()
        if row is None:
            raise GovernanceError("unknown claim")
        return {"manifest": json.loads(row[0]), "session_id": row[1]}

    def _next_sequence(self) -> int:
        row = self._db.execute(
            "SELECT COALESCE(MAX(sequence),0)+1 FROM m71_events"
        ).fetchone()
        return row[0]

    @staticmethod
    def _tect_authorized(record: Any) -> bool:
        if not isinstance(record, Mapping):
            return False
        refs = record.get("evidence_refs")
        return (
            record.get("decision") == "AUTHORIZED"
            and isinstance(record.get("review_id"), str)
            and bool(record["review_id"].strip())
            and isinstance(refs, list) and bool(refs)
            and all(isinstance(ref, str) and ref.strip() for ref in refs)
            and record.get("independent_review") is True
            and record.get("counterexamples_considered") is True
            and isinstance(record.get("scope"), str)
            and bool(record["scope"].strip())
        )
