"""Versioned, integrity-checked persistence for IMIA proof/evidence registries.

Snapshots are immutable SQLite records with a SHA-256 predecessor chain. Hashes
provide corruption/tamper evidence, not authenticity, signatures, or consensus.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from threading import RLock
from typing import Any

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.proof_registry import ProofRegistry

SNAPSHOT_SCHEMA = "imia.irrl.registry-snapshot.v1"
ZERO_DIGEST = "0" * 64


class RegistrySnapshotError(ValueError):
    """Raised when a registry snapshot cannot be saved, verified, or restored."""


class SnapshotConcurrencyError(RegistrySnapshotError):
    """Raised when the caller's expected snapshot version is stale."""


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _hash(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


class PersistentRegistryAdapter:
    """Persist and restore the existing IMIA registries without replacing references.

    The proof and evidence registry objects are updated in place on restore, so
    an IndependentReviewGateway holding those objects continues to use them.
    Calls through this adapter are serialized. External readers should coordinate
    through the same application-level lock during restoration.
    """

    def __init__(self, database: str | Path, proof_registry: ProofRegistry,
                 evidence_registry: CampaignEvidenceRegistry):
        if evidence_registry.proof_registry is not proof_registry:
            raise RegistrySnapshotError(
                "proof_registry and evidence_registry must share the same ProofRegistry object"
            )
        self.database = str(database)
        self.proof_registry = proof_registry
        self.evidence_registry = evidence_registry
        self._lock = RLock()
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 30000")
        return db

    def _initialize(self) -> None:
        with closing(self._connect()) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS irrl_registry_snapshots (
                    version INTEGER PRIMARY KEY,
                    schema_version TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    previous_digest TEXT NOT NULL,
                    snapshot_digest TEXT NOT NULL UNIQUE
                )
            """)
            db.executescript("""
                CREATE TRIGGER IF NOT EXISTS irrl_registry_snapshots_no_update
                BEFORE UPDATE ON irrl_registry_snapshots BEGIN
                    SELECT RAISE(ABORT, 'registry snapshots are immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS irrl_registry_snapshots_no_delete
                BEFORE DELETE ON irrl_registry_snapshots BEGIN
                    SELECT RAISE(ABORT, 'registry snapshots are immutable');
                END;
            """)

    def _payload(self) -> dict[str, Any]:
        proof = self.proof_registry.to_dict()
        evidence = self.evidence_registry.to_dict()
        if evidence.get("proof_registry") != proof:
            raise RegistrySnapshotError(
                "evidence registry embeds a different proof-registry state"
            )
        errors = self.proof_registry.validate()
        if errors:
            raise RegistrySnapshotError("proof registry invalid: " + "; ".join(errors))
        # Round-trip in temporary objects to validate evidence and campaign records
        # before any durable write is attempted.
        try:
            CampaignEvidenceRegistry.from_dict(evidence)
        except (KeyError, TypeError, ValueError) as exc:
            raise RegistrySnapshotError(f"evidence registry invalid: {exc}") from exc
        return {
            "schema": SNAPSHOT_SCHEMA,
            "proof_registry": proof,
            "campaign_evidence_registry": evidence,
        }

    def save(self, *, expected_version: int | None = None) -> dict[str, Any]:
        """Append one complete snapshot; expected_version provides optimistic locking."""
        with self._lock:
            payload = self._payload()
            with closing(self._connect()) as db, db:
                db.execute("BEGIN IMMEDIATE")
                latest = db.execute(
                    "SELECT version,snapshot_digest FROM irrl_registry_snapshots "
                    "ORDER BY version DESC LIMIT 1"
                ).fetchone()
                current_version = latest["version"] if latest else 0
                if expected_version is not None and expected_version != current_version:
                    raise SnapshotConcurrencyError(
                        f"stale expected_version {expected_version}; current version is {current_version}"
                    )
                version = current_version + 1
                previous_digest = latest["snapshot_digest"] if latest else ZERO_DIGEST
                created_at = datetime.now(timezone.utc).isoformat()
                envelope = {
                    "schema_version": SNAPSHOT_SCHEMA,
                    "version": version,
                    "created_at": created_at,
                    "previous_digest": previous_digest,
                    "payload": payload,
                }
                snapshot_digest = _hash(envelope)
                db.execute(
                    """INSERT INTO irrl_registry_snapshots
                       (version,schema_version,created_at,payload_json,previous_digest,snapshot_digest)
                       VALUES (?,?,?,?,?,?)""",
                    (version, SNAPSHOT_SCHEMA, created_at, _canonical(payload),
                     previous_digest, snapshot_digest),
                )
            return {
                "version": version,
                "snapshot_digest": snapshot_digest,
                "previous_digest": previous_digest,
                "created_at": created_at,
            }

    def verify(self) -> dict[str, Any]:
        """Verify every snapshot digest and predecessor link from the genesis record."""
        with self._lock, self._connect() as db:
            rows = db.execute(
                "SELECT * FROM irrl_registry_snapshots ORDER BY version"
            ).fetchall()
        previous_digest = ZERO_DIGEST
        expected_version = 1
        for row in rows:
            if row["version"] != expected_version:
                return {"valid": False, "version": row["version"],
                        "reason": "snapshot version sequence is not contiguous"}
            if row["schema_version"] != SNAPSHOT_SCHEMA:
                return {"valid": False, "version": row["version"],
                        "reason": "unsupported snapshot schema"}
            try:
                payload = json.loads(row["payload_json"])
                envelope = {
                    "schema_version": row["schema_version"],
                    "version": row["version"],
                    "created_at": row["created_at"],
                    "previous_digest": row["previous_digest"],
                    "payload": payload,
                }
                actual = _hash(envelope)
            except (TypeError, ValueError, json.JSONDecodeError):
                return {"valid": False, "version": row["version"],
                        "reason": "snapshot payload is not canonical JSON data"}
            if row["previous_digest"] != previous_digest or row["snapshot_digest"] != actual:
                return {"valid": False, "version": row["version"],
                        "reason": "snapshot digest or predecessor link mismatch"}
            previous_digest = actual
            expected_version += 1
        return {
            "valid": True,
            "versions_checked": len(rows),
            "latest_version": expected_version - 1,
            "head_digest": previous_digest,
        }

    def restore(self, *, version: int | None = None) -> dict[str, Any]:
        """Validate a snapshot fully, then restore both existing objects in place."""
        with self._lock, closing(self._connect()) as db:
            db.execute("BEGIN")
            rows = db.execute(
                "SELECT * FROM irrl_registry_snapshots ORDER BY version"
            ).fetchall()
            integrity = self._verify_rows(rows)
            if not integrity["valid"]:
                raise RegistrySnapshotError(
                    f"snapshot chain invalid at version {integrity.get('version')}: "
                    f"{integrity.get('reason')}"
                )
            if not rows:
                raise RegistrySnapshotError("no registry snapshots are available")
            selected = rows[-1] if version is None else next(
                (row for row in rows if row["version"] == version), None
            )
            if selected is None:
                raise RegistrySnapshotError(f"unknown snapshot version: {version}")
            payload = json.loads(selected["payload_json"])
            if payload.get("schema") != SNAPSHOT_SCHEMA:
                raise RegistrySnapshotError("unsupported registry payload schema")
            try:
                staged_proof = ProofRegistry.from_dict(payload["proof_registry"])
                proof_errors = staged_proof.validate()
                if proof_errors:
                    raise ValueError("proof registry invalid: " + "; ".join(proof_errors))
                staged_evidence = CampaignEvidenceRegistry.from_dict(
                    payload["campaign_evidence_registry"]
                )
                if staged_evidence.proof_registry.to_dict() != staged_proof.to_dict():
                    raise ValueError("proof/evidence registry snapshot mismatch")
            except (KeyError, TypeError, ValueError) as exc:
                raise RegistrySnapshotError(f"snapshot restoration rejected: {exc}") from exc

            # Preserve object identity for the gateway and other existing consumers.
            self.proof_registry.claims = staged_proof.claims
            self.proof_registry.assumptions = staged_proof.assumptions
            self.proof_registry.dependencies = staged_proof.dependencies
            self.proof_registry.formal_checks = staged_proof.formal_checks
            self.proof_registry.traceability_reviews = staged_proof.traceability_reviews
            self.evidence_registry.evidence = staged_evidence.evidence
            self.evidence_registry.campaigns = staged_evidence.campaigns
            self.evidence_registry.proof_registry = self.proof_registry
            db.commit()
            return {
                "restored": True,
                "version": selected["version"],
                "snapshot_digest": selected["snapshot_digest"],
                "proof_claims": len(self.proof_registry.claims),
                "evidence_records": len(self.evidence_registry.evidence),
                "campaign_runs": len(self.evidence_registry.campaigns),
            }

    @staticmethod
    def _verify_rows(rows: list[sqlite3.Row]) -> dict[str, Any]:
        previous_digest = ZERO_DIGEST
        expected_version = 1
        for row in rows:
            if row["version"] != expected_version:
                return {"valid": False, "version": row["version"],
                        "reason": "snapshot version sequence is not contiguous"}
            if row["schema_version"] != SNAPSHOT_SCHEMA:
                return {"valid": False, "version": row["version"],
                        "reason": "unsupported snapshot schema"}
            try:
                payload = json.loads(row["payload_json"])
                envelope = {
                    "schema_version": row["schema_version"],
                    "version": row["version"],
                    "created_at": row["created_at"],
                    "previous_digest": row["previous_digest"],
                    "payload": payload,
                }
                digest = _hash(envelope)
            except (TypeError, ValueError, json.JSONDecodeError):
                return {"valid": False, "version": row["version"],
                        "reason": "snapshot payload is not canonical JSON data"}
            if row["previous_digest"] != previous_digest or row["snapshot_digest"] != digest:
                return {"valid": False, "version": row["version"],
                        "reason": "snapshot digest or predecessor link mismatch"}
            previous_digest = digest
            expected_version += 1
        return {"valid": True, "latest_version": expected_version - 1}
