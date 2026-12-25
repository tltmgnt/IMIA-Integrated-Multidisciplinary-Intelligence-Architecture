"""Host-governed, durable worker public-key enrollment and revocation.

This registry stores public keys only. Enrollment authorization, private-key
custody, identity proofing, and trust in the host operator remain external.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class WorkerKeyRegistryError(RuntimeError):
    """Base exception for worker-key lifecycle operations."""


class WorkerKeyRegistryConflict(WorkerKeyRegistryError):
    """Raised for stale versions, duplicate IDs, or invalid lifecycle transitions."""


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class WorkerKeyRegistry:
    """SQLite-backed append-only enrollment/revocation registry with CAS versioning."""

    def __init__(self, database: str | Path, *, timeout: float = 5.0) -> None:
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
            raise ValueError("timeout must be positive")
        self.database = Path(database)
        self.timeout = float(timeout)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = FULL")
            connection.execute(
                """CREATE TABLE IF NOT EXISTS worker_key_registry (
                    key_id TEXT PRIMARY KEY,
                    public_key BLOB NOT NULL CHECK(length(public_key) = 32),
                    status TEXT NOT NULL CHECK(status IN ('ACTIVE', 'REVOKED')),
                    enrolled_by TEXT NOT NULL,
                    enrollment_reason TEXT NOT NULL,
                    enrolled_at TEXT NOT NULL,
                    revoked_by TEXT,
                    revocation_reason TEXT,
                    revoked_at TEXT
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS worker_key_registry_events (
                    sequence INTEGER PRIMARY KEY,
                    event_json TEXT NOT NULL,
                    event_digest TEXT NOT NULL UNIQUE
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS worker_key_registry_meta (
                    singleton INTEGER PRIMARY KEY CHECK(singleton = 1),
                    version INTEGER NOT NULL,
                    head_digest TEXT NOT NULL
                )"""
            )
            connection.execute(
                "INSERT OR IGNORE INTO worker_key_registry_meta VALUES (1, 0, ?)",
                ("0" * 64,),
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database, timeout=self.timeout)
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    @staticmethod
    def _actor_reason(actor: str, reason: str) -> None:
        if not isinstance(actor, str) or not actor.strip():
            raise ValueError("actor must be a nonempty string")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason must be a nonempty string")

    def _append(self, connection: sqlite3.Connection, event_type: str, payload: dict[str, Any]) -> int:
        version, previous = connection.execute(
            "SELECT version, head_digest FROM worker_key_registry_meta WHERE singleton = 1"
        ).fetchone()
        event = {
            "sequence": version, "event_type": event_type,
            "payload": payload, "previous_digest": previous,
        }
        digest = _digest(event)
        event["event_digest"] = digest
        connection.execute(
            "INSERT INTO worker_key_registry_events VALUES (?, ?, ?)",
            (version, _canonical(event), digest),
        )
        connection.execute(
            "UPDATE worker_key_registry_meta SET version = ?, head_digest = ? WHERE singleton = 1",
            (version + 1, digest),
        )
        return version + 1

    def version(self) -> int:
        with self._connect() as connection:
            return int(connection.execute(
                "SELECT version FROM worker_key_registry_meta WHERE singleton = 1"
            ).fetchone()[0])

    def enroll(
        self, key_id: str, public_key: bytes, *, actor: str, reason: str,
        expected_version: int,
    ) -> dict[str, Any]:
        self._actor_reason(actor, reason)
        if not isinstance(key_id, str) or not key_id.strip():
            raise ValueError("key_id must be a nonempty string")
        if not isinstance(public_key, bytes) or len(public_key) != 32:
            raise ValueError("public_key must be 32 raw Ed25519 bytes")
        if type(expected_version) is not int or expected_version < 0:
            raise ValueError("expected_version must be a non-negative integer")
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            version = connection.execute(
                "SELECT version FROM worker_key_registry_meta WHERE singleton = 1"
            ).fetchone()[0]
            if version != expected_version:
                raise WorkerKeyRegistryConflict("stale registry version")
            if connection.execute(
                "SELECT 1 FROM worker_key_registry WHERE key_id = ?", (key_id,)
            ).fetchone():
                raise WorkerKeyRegistryConflict("key_id is immutable and cannot be reused")
            enrolled_at = _now()
            connection.execute(
                """INSERT INTO worker_key_registry
                   (key_id, public_key, status, enrolled_by, enrollment_reason, enrolled_at)
                   VALUES (?, ?, 'ACTIVE', ?, ?, ?)""",
                (key_id, public_key, actor, reason, enrolled_at),
            )
            new_version = self._append(connection, "KEY_ENROLLED", {
                "key_id": key_id, "public_key_digest": hashlib.sha256(public_key).hexdigest(),
                "actor": actor, "reason": reason,
            })
        return {"key_id": key_id, "status": "ACTIVE", "registry_version": new_version}

    def revoke(
        self, key_id: str, *, actor: str, reason: str, expected_version: int,
    ) -> dict[str, Any]:
        self._actor_reason(actor, reason)
        if type(expected_version) is not int or expected_version < 0:
            raise ValueError("expected_version must be a non-negative integer")
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            version = connection.execute(
                "SELECT version FROM worker_key_registry_meta WHERE singleton = 1"
            ).fetchone()[0]
            if version != expected_version:
                raise WorkerKeyRegistryConflict("stale registry version")
            row = connection.execute(
                "SELECT status FROM worker_key_registry WHERE key_id = ?", (key_id,)
            ).fetchone()
            if row is None or row[0] != "ACTIVE":
                raise WorkerKeyRegistryConflict("only an active enrolled key can be revoked")
            revoked_at = _now()
            connection.execute(
                """UPDATE worker_key_registry SET status = 'REVOKED',
                   revoked_by = ?, revocation_reason = ?, revoked_at = ? WHERE key_id = ?""",
                (actor, reason, revoked_at, key_id),
            )
            new_version = self._append(connection, "KEY_REVOKED", {
                "key_id": key_id, "actor": actor, "reason": reason,
            })
        return {"key_id": key_id, "status": "REVOKED", "registry_version": new_version}

    def rotate(
        self, old_key_id: str, new_key_id: str, new_public_key: bytes, *,
        actor: str, reason: str, expected_version: int,
    ) -> dict[str, Any]:
        """Atomically revoke an active key and enroll a fresh, never-used key ID."""
        self._actor_reason(actor, reason)
        if not isinstance(new_public_key, bytes) or len(new_public_key) != 32:
            raise ValueError("new_public_key must be 32 raw Ed25519 bytes")
        if not isinstance(new_key_id, str) or not new_key_id.strip():
            raise ValueError("new_key_id must be a nonempty string")
        if new_key_id == old_key_id:
            raise ValueError("rotation requires a new key_id")
        if type(expected_version) is not int or expected_version < 0:
            raise ValueError("expected_version must be a non-negative integer")
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            version = connection.execute(
                "SELECT version FROM worker_key_registry_meta WHERE singleton = 1"
            ).fetchone()[0]
            if version != expected_version:
                raise WorkerKeyRegistryConflict("stale registry version")
            old = connection.execute(
                "SELECT status FROM worker_key_registry WHERE key_id = ?", (old_key_id,)
            ).fetchone()
            if old is None or old[0] != "ACTIVE":
                raise WorkerKeyRegistryConflict("old key is not active")
            if connection.execute(
                "SELECT 1 FROM worker_key_registry WHERE key_id = ?", (new_key_id,)
            ).fetchone():
                raise WorkerKeyRegistryConflict("new key_id has already been used")
            now = _now()
            connection.execute(
                """UPDATE worker_key_registry SET status='REVOKED',
                   revoked_by=?, revocation_reason=?, revoked_at=? WHERE key_id=?""",
                (actor, reason, now, old_key_id),
            )
            connection.execute(
                """INSERT INTO worker_key_registry
                   (key_id, public_key, status, enrolled_by, enrollment_reason, enrolled_at)
                   VALUES (?, ?, 'ACTIVE', ?, ?, ?)""",
                (new_key_id, new_public_key, actor, reason, now),
            )
            next_version = self._append(connection, "KEY_ROTATED", {
                "old_key_id": old_key_id, "new_key_id": new_key_id,
                "new_public_key_digest": hashlib.sha256(new_public_key).hexdigest(),
                "actor": actor, "reason": reason,
            })
        return {
            "old_key_id": old_key_id, "old_status": "REVOKED",
            "new_key_id": new_key_id, "new_status": "ACTIVE",
            "registry_version": next_version,
        }

    def _verify_history_connection(self, connection: sqlite3.Connection) -> dict[str, Any]:
        """Verify the event chain and reconstruct the live key-table projection.

        The caller owns a read transaction so history, metadata, and projection
        are observed from one SQLite snapshot.
        """
        rows = connection.execute(
            "SELECT sequence, event_json, event_digest FROM worker_key_registry_events ORDER BY sequence"
        ).fetchall()
        meta = connection.execute(
            "SELECT version, head_digest FROM worker_key_registry_meta WHERE singleton=1"
        ).fetchone()
        if meta is None:
            raise WorkerKeyRegistryError("worker key registry metadata is missing")
        version, head = meta
        previous = "0" * 64
        projection: dict[str, dict[str, Any]] = {}

        for index, (sequence, raw, stored_digest) in enumerate(rows):
            try:
                event = json.loads(raw)
                if not isinstance(event, dict) or set(event) != {
                    "sequence", "event_type", "payload", "previous_digest", "event_digest"
                }:
                    raise ValueError("invalid event shape")
                calculated = _digest({
                    key: value for key, value in event.items() if key != "event_digest"
                })
                if (
                    sequence != index or event["sequence"] != index
                    or event["previous_digest"] != previous
                    or event["event_digest"] != calculated or stored_digest != calculated
                ):
                    raise ValueError("invalid event digest chain")
                payload = event["payload"]
                if not isinstance(payload, dict):
                    raise ValueError("invalid event payload")

                event_type = event["event_type"]
                if event_type == "KEY_ENROLLED":
                    if set(payload) != {"key_id", "public_key_digest", "actor", "reason"}:
                        raise ValueError("invalid enrollment payload")
                    key_id = payload["key_id"]
                    if not isinstance(key_id, str) or not key_id or key_id in projection:
                        raise ValueError("duplicate or invalid enrolled key ID")
                    if not all(isinstance(payload[name], str) and payload[name] for name in (
                        "public_key_digest", "actor", "reason"
                    )):
                        raise ValueError("invalid enrollment metadata")
                    if len(payload["public_key_digest"]) != 64:
                        raise ValueError("invalid public-key digest")
                    projection[key_id] = {
                        "public_key_digest": payload["public_key_digest"],
                        "status": "ACTIVE",
                        "enrolled_by": payload["actor"],
                        "enrollment_reason": payload["reason"],
                        "revoked_by": None,
                        "revocation_reason": None,
                    }
                elif event_type == "KEY_REVOKED":
                    if set(payload) != {"key_id", "actor", "reason"}:
                        raise ValueError("invalid revocation payload")
                    key_id = payload["key_id"]
                    current = projection.get(key_id)
                    if current is None or current["status"] != "ACTIVE":
                        raise ValueError("revocation does not follow an active enrollment")
                    if not all(isinstance(payload[name], str) and payload[name] for name in (
                        "actor", "reason"
                    )):
                        raise ValueError("invalid revocation metadata")
                    current["status"] = "REVOKED"
                    current["revoked_by"] = payload["actor"]
                    current["revocation_reason"] = payload["reason"]
                elif event_type == "KEY_ROTATED":
                    if set(payload) != {
                        "old_key_id", "new_key_id", "new_public_key_digest", "actor", "reason"
                    }:
                        raise ValueError("invalid rotation payload")
                    old_id, new_id = payload["old_key_id"], payload["new_key_id"]
                    old = projection.get(old_id)
                    if old is None or old["status"] != "ACTIVE" or new_id in projection:
                        raise ValueError("invalid rotation transition")
                    if not all(isinstance(payload[name], str) and payload[name] for name in (
                        "new_public_key_digest", "actor", "reason"
                    )) or len(payload["new_public_key_digest"]) != 64:
                        raise ValueError("invalid rotation metadata")
                    old["status"] = "REVOKED"
                    old["revoked_by"] = payload["actor"]
                    old["revocation_reason"] = payload["reason"]
                    projection[new_id] = {
                        "public_key_digest": payload["new_public_key_digest"],
                        "status": "ACTIVE",
                        "enrolled_by": payload["actor"],
                        "enrollment_reason": payload["reason"],
                        "revoked_by": None,
                        "revocation_reason": None,
                    }
                else:
                    raise ValueError("unknown worker key event type")
                previous = calculated
            except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
                raise WorkerKeyRegistryError(
                    f"worker key registry event history is invalid at sequence {index}"
                ) from exc

        if version != len(rows) or head != previous:
            raise WorkerKeyRegistryError("worker key registry head does not match its history")

        actual_rows = connection.execute(
            """SELECT key_id, public_key, status, enrolled_by, enrollment_reason,
                      revoked_by, revocation_reason, revoked_at
               FROM worker_key_registry"""
        ).fetchall()
        actual = {row[0]: row[1:] for row in actual_rows}
        if set(actual) != set(projection):
            raise WorkerKeyRegistryError("worker key registry projection key IDs do not match history")
        for key_id, expected in projection.items():
            public_key, status, enrolled_by, enrollment_reason, revoked_by, revocation_reason, revoked_at = actual[key_id]
            if (
                hashlib.sha256(bytes(public_key)).hexdigest() != expected["public_key_digest"]
                or status != expected["status"]
                or enrolled_by != expected["enrolled_by"]
                or enrollment_reason != expected["enrollment_reason"]
                or revoked_by != expected["revoked_by"]
                or revocation_reason != expected["revocation_reason"]
                or (status == "REVOKED" and not revoked_at)
                or (status == "ACTIVE" and revoked_at is not None)
            ):
                raise WorkerKeyRegistryError(
                    f"worker key registry projection does not match history for {key_id}"
                )
        return {"valid": True, "version": version, "head_digest": head}

    def trusted_public_keys(self) -> dict[str, bytes]:
        """Return active keys only after validating history and projection."""
        with self._connect() as connection:
            connection.execute("BEGIN")
            self._verify_history_connection(connection)
            rows = connection.execute(
                "SELECT key_id, public_key FROM worker_key_registry WHERE status='ACTIVE'"
            ).fetchall()
        return {key_id: bytes(public_key) for key_id, public_key in rows}

    def verify_history(self) -> dict[str, Any]:
        """Verify the audit chain and ensure the live key table matches its replay."""
        with self._connect() as connection:
            connection.execute("BEGIN")
            return self._verify_history_connection(connection)
