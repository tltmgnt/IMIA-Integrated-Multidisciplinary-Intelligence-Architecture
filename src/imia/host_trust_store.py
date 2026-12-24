"""Durable SQLite trust registry and atomic host-attestation nonce consumption.

The database provides local transactional persistence, not a hosted KMS or an
authorization system. Enrollment/revocation callers must enforce governance.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .host_attestation import validate_host_attestation


class HostTrustStoreError(RuntimeError):
    """Raised when the durable host trust store cannot safely complete an operation."""


class SQLiteHostTrustStore:
    """Transactional host-key registry and replay-protection store."""

    def __init__(self, database_path: str | Path, *, timeout_seconds: float = 10.0):
        self.database_path = str(database_path)
        if not self.database_path:
            raise HostTrustStoreError("database_path must be nonempty")
        self.timeout_seconds = timeout_seconds
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(
            self.database_path, timeout=self.timeout_seconds, isolation_level=None,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
        return connection

    def _initialize(self) -> None:
        if self.database_path != ":memory:":
            Path(self.database_path).expanduser().resolve().parent.mkdir(
                parents=True, exist_ok=True
            )
        with closing(self._connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS host_keys (
                    key_id TEXT PRIMARY KEY,
                    host_id TEXT NOT NULL,
                    public_key BLOB NOT NULL CHECK(length(public_key) = 32),
                    enrolled_at TEXT NOT NULL,
                    revoked_at TEXT,
                    enrollment_actor TEXT NOT NULL,
                    revocation_actor TEXT
                );
                CREATE INDEX IF NOT EXISTS host_keys_host_id ON host_keys(host_id);
                CREATE TABLE IF NOT EXISTS consumed_nonces (
                    nonce TEXT PRIMARY KEY,
                    attestation_id TEXT NOT NULL,
                    host_id TEXT NOT NULL,
                    consumed_at TEXT NOT NULL,
                    attestation_digest TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS trust_audit (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    details_json TEXT NOT NULL
                );
            """)

    def enroll_host_key(
        self, *, key_id: str, host_id: str, public_key: bytes, actor: str,
    ) -> None:
        """Enroll a unique Ed25519 public key; actor authorization is external."""
        for field, value in (("key_id", key_id), ("host_id", host_id), ("actor", actor)):
            if not isinstance(value, str) or not value.strip():
                raise HostTrustStoreError(f"{field} must be a nonempty string")
        if not isinstance(public_key, bytes) or len(public_key) != 32:
            raise HostTrustStoreError("public_key must be 32 raw Ed25519 bytes")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute(
                    "INSERT INTO host_keys(key_id,host_id,public_key,enrolled_at,enrollment_actor) "
                    "VALUES(?,?,?,?,?)",
                    (key_id, host_id, public_key, now, actor),
                )
                db.execute(
                    "INSERT INTO trust_audit(event_type,actor,occurred_at,details_json) "
                    "VALUES(?,?,?,?)",
                    ("HOST_KEY_ENROLLED", actor, now, json.dumps(
                        {"key_id": key_id, "host_id": host_id}, sort_keys=True
                    )),
                )
                db.commit()
            except Exception:
                db.rollback()
                raise

    def revoke_host_key(self, *, key_id: str, actor: str) -> bool:
        """Revoke a key; returns False if absent or already revoked."""
        if not isinstance(key_id, str) or not key_id.strip():
            raise HostTrustStoreError("key_id must be nonempty")
        if not isinstance(actor, str) or not actor.strip():
            raise HostTrustStoreError("actor must be nonempty")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                cursor = db.execute(
                    "UPDATE host_keys SET revoked_at=?, revocation_actor=? "
                    "WHERE key_id=? AND revoked_at IS NULL",
                    (now, actor, key_id),
                )
                if cursor.rowcount:
                    db.execute(
                        "INSERT INTO trust_audit(event_type,actor,occurred_at,details_json) "
                        "VALUES(?,?,?,?)",
                        ("HOST_KEY_REVOKED", actor, now, json.dumps(
                            {"key_id": key_id}, sort_keys=True
                        )),
                    )
                db.commit()
                return cursor.rowcount == 1
            except Exception:
                db.rollback()
                raise

    def active_host_keys(self) -> dict[str, bytes]:
        """Return the active key allowlist. Intended for diagnostics/integration."""
        with self._connect() as db:
            rows = db.execute(
                "SELECT key_id,public_key FROM host_keys WHERE revoked_at IS NULL"
            ).fetchall()
        return {row["key_id"]: bytes(row["public_key"]) for row in rows}

    def validate_and_consume(
        self,
        attestation: Any,
        *,
        expected: dict[str, str],
        now: datetime | None = None,
        max_age_seconds: int = 300,
        max_validity_seconds: int = 600,
    ) -> dict[str, Any]:
        """Validate and atomically consume a nonce under one SQLite write lock.

        A successful return means this database committed the nonce. Callers
        must still protect the database file, backups, and filesystem from
        rollback or replacement. Use a shared transactional database for
        multi-instance deployments; a copied SQLite file is not global replay
        protection.
        """
        if not isinstance(attestation, dict):
            return {
                "status": "BLOCKED",
                "errors": ["attestation must be an object"],
                "nonce_consumed_persistently": False,
                "theorem_verified": False,
                "solution_claim": False,
            }
        nonce = attestation.get("nonce")
        key_id = attestation.get("host_key_id")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                key = db.execute(
                    "SELECT host_id,public_key FROM host_keys "
                    "WHERE key_id=? AND revoked_at IS NULL",
                    (key_id,),
                ).fetchone() if isinstance(key_id, str) else None
                if key is None:
                    db.rollback()
                    return {
                        "status": "BLOCKED",
                        "errors": ["host key is not enrolled or has been revoked"],
                        "nonce_consumed_persistently": False,
                        "theorem_verified": False,
                        "solution_claim": False,
                    }
                if attestation.get("host_id") != key["host_id"]:
                    db.rollback()
                    return {
                        "status": "BLOCKED",
                        "errors": ["attested host_id does not match enrolled key owner"],
                        "nonce_consumed_persistently": False,
                        "theorem_verified": False,
                        "solution_claim": False,
                    }
                consumed = db.execute(
                    "SELECT 1 FROM consumed_nonces WHERE nonce=?", (nonce,)
                ).fetchone() if isinstance(nonce, str) else None
                if consumed:
                    db.rollback()
                    return {
                        "status": "BLOCKED",
                        "errors": ["attestation nonce has already been consumed"],
                        "nonce_consumed_persistently": False,
                        "theorem_verified": False,
                        "solution_claim": False,
                    }
                result = validate_host_attestation(
                    attestation,
                    trusted_host_keys={key_id: bytes(key["public_key"])},
                    expected=expected,
                    consumed_nonces=frozenset(),
                    now=now,
                    max_age_seconds=max_age_seconds,
                    max_validity_seconds=max_validity_seconds,
                )
                if result.get("status") != "HOST_ATTESTATION_VALID":
                    db.rollback()
                    result["nonce_consumed_persistently"] = False
                    return result
                consumed_at = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()
                db.execute(
                    "INSERT INTO consumed_nonces(nonce,attestation_id,host_id,consumed_at,attestation_digest) "
                    "VALUES(?,?,?,?,?)",
                    (nonce, attestation["attestation_id"], attestation["host_id"],
                     consumed_at, result["attestation_digest"]),
                )
                db.execute(
                    "INSERT INTO trust_audit(event_type,actor,occurred_at,details_json) "
                    "VALUES(?,?,?,?)",
                    ("HOST_ATTESTATION_ACCEPTED", "validator", consumed_at, json.dumps({
                        "attestation_id": attestation["attestation_id"],
                        "host_id": attestation["host_id"],
                        "nonce": nonce,
                        "attestation_digest": result["attestation_digest"],
                    }, sort_keys=True)),
                )
                db.commit()
                result["nonce_consumed_persistently"] = True
                result["nonce_store"] = "sqlite_transaction"
                return result
            except sqlite3.IntegrityError:
                db.rollback()
                return {
                    "status": "BLOCKED",
                    "errors": ["nonce was concurrently consumed"],
                    "nonce_consumed_persistently": False,
                    "theorem_verified": False,
                    "solution_claim": False,
                }
            except Exception:
                db.rollback()
                raise
