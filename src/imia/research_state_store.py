"""SQLite-backed append-only research event and artifact ledger.

The store provides durable, transactionally appended, hash-linked records. It is
not a tamper-proof/WORM service and does not authenticate external evidence.
"""
from __future__ import annotations

import hashlib
import json
import math
import sqlite3
import types
from collections.abc import Mapping
from pathlib import Path
from threading import RLock
from typing import Any

SCHEMA = "imia.durable-research-state-store.v1"
ZERO_DIGEST = "0" * 64


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def canonical_digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _valid_digest(value: Any) -> bool:
    return (
        isinstance(value, str) and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


class ResearchStateStore:
    """Durable SQLite event and artifact store with per-session hash chains."""

    def __init__(self, database_path: str | Path, *, timeout_seconds: float = 5.0) -> None:
        if not isinstance(database_path, (str, Path)) or not str(database_path).strip():
            raise ValueError("database_path must be a non-empty path")
        if (isinstance(timeout_seconds, bool)
                or not isinstance(timeout_seconds, (int, float))
                or not math.isfinite(timeout_seconds) or timeout_seconds <= 0):
            raise ValueError("timeout_seconds must be finite and positive")
        self.database_path = (
            ":memory:" if str(database_path) == ":memory:"
            else str(Path(database_path).expanduser())
        )
        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._connection = sqlite3.connect(
            self.database_path, timeout=float(timeout_seconds),
            isolation_level=None, check_same_thread=False,
        )
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.execute("PRAGMA synchronous = FULL")
        if self.database_path != ":memory:":
            self._connection.execute("PRAGMA journal_mode = WAL")
        self._initialize()

    def _initialize(self) -> None:
        with self._lock:
            self._connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS research_events (
                    session_id TEXT NOT NULL,
                    sequence INTEGER NOT NULL CHECK(sequence >= 0),
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    previous_digest TEXT NOT NULL,
                    event_digest TEXT NOT NULL,
                    PRIMARY KEY(session_id, sequence),
                    UNIQUE(session_id, event_digest)
                );
                CREATE TABLE IF NOT EXISTS research_artifacts (
                    session_id TEXT NOT NULL,
                    artifact_id TEXT NOT NULL,
                    artifact_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    PRIMARY KEY(session_id, artifact_id)
                );
                CREATE TABLE IF NOT EXISTS research_checkpoints (
                    session_id TEXT NOT NULL,
                    checkpoint_id TEXT NOT NULL,
                    event_sequence INTEGER NOT NULL CHECK(event_sequence >= 0),
                    event_digest TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    PRIMARY KEY(session_id, checkpoint_id),
                    UNIQUE(session_id, event_sequence)
                );
                CREATE INDEX IF NOT EXISTS idx_research_events_type
                    ON research_events(session_id, event_type);
                CREATE INDEX IF NOT EXISTS idx_research_artifacts_type
                    ON research_artifacts(session_id, artifact_type);
                """
            )

    def append_event(self, session_id: str, event: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be non-empty")
        if not isinstance(event, Mapping):
            raise TypeError("event must be a mapping")
        record = dict(event)
        required = {"sequence", "event_type", "payload", "previous_digest", "event_digest"}
        if set(record) != required:
            raise ValueError("event must contain exactly the required hash-chain fields")
        sequence = record["sequence"]
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 0:
            raise ValueError("event sequence must be a non-negative integer")
        if not isinstance(record["event_type"], str) or not record["event_type"].strip():
            raise ValueError("event_type must be non-empty")
        if not isinstance(record["payload"], dict):
            raise TypeError("event payload must be a JSON object")
        if not _valid_digest(record["previous_digest"]) or not _valid_digest(record["event_digest"]):
            raise ValueError("event digests must be lowercase SHA-256 values")
        try:
            payload_json = canonical_bytes(record["payload"]).decode("utf-8")
            unsigned = {key: value for key, value in record.items() if key != "event_digest"}
            canonical_event_digest = canonical_digest(unsigned)
        except (TypeError, ValueError) as exc:
            raise ValueError("event must contain finite canonical JSON data") from exc
        if canonical_event_digest != record["event_digest"]:
            raise ValueError("event_digest does not match event content")

        with self._lock:
            connection = self._connection
            connection.execute("BEGIN IMMEDIATE")
            try:
                if not self.verify_session(session_id)["audit_valid"]:
                    raise ValueError("existing session audit is invalid; refusing to append")
                previous = connection.execute(
                    "SELECT sequence, event_digest FROM research_events "
                    "WHERE session_id = ? ORDER BY sequence DESC LIMIT 1",
                    (session_id,),
                ).fetchone()
                expected_sequence = 0 if previous is None else int(previous["sequence"]) + 1
                expected_previous = ZERO_DIGEST if previous is None else previous["event_digest"]
                if sequence < expected_sequence:
                    existing = connection.execute(
                        "SELECT event_digest, payload_json, event_type, previous_digest "
                        "FROM research_events WHERE session_id = ? AND sequence = ?",
                        (session_id, sequence),
                    ).fetchone()
                    if (
                        existing is not None
                        and existing["event_digest"] == record["event_digest"]
                        and existing["payload_json"] == payload_json
                        and existing["event_type"] == record["event_type"]
                        and existing["previous_digest"] == record["previous_digest"]
                    ):
                        connection.execute("COMMIT")
                        return {"stored": False, "decision": "ALREADY_STORED"}
                    raise ValueError("conflicting event reuse at an existing sequence")
                if sequence != expected_sequence:
                    raise ValueError("event sequence is not contiguous")
                if record["previous_digest"] != expected_previous:
                    raise ValueError("event previous_digest does not match stored chain head")
                connection.execute(
                    "INSERT INTO research_events "
                    "(session_id, sequence, event_type, payload_json, previous_digest, event_digest) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (session_id, sequence, record["event_type"], payload_json,
                     record["previous_digest"], record["event_digest"]),
                )
                connection.execute("COMMIT")
                return {"stored": True, "decision": "EVENT_APPENDED"}
            except Exception:
                connection.execute("ROLLBACK")
                raise

    def put_artifact(
        self,
        session_id: str,
        artifact_id: str,
        artifact_type: str,
        payload: Any,
    ) -> dict[str, Any]:
        for name, value in (
            ("session_id", session_id), ("artifact_id", artifact_id),
            ("artifact_type", artifact_type),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty")
        try:
            payload_json = canonical_bytes(payload).decode("utf-8")
            payload_digest = canonical_digest({
                "artifact_id": artifact_id, "artifact_type": artifact_type,
                "payload": payload,
            })
        except (TypeError, ValueError) as exc:
            raise ValueError("artifact payload must be finite canonical JSON data") from exc
        with self._lock:
            connection = self._connection
            connection.execute("BEGIN IMMEDIATE")
            try:
                if not self.verify_session(session_id)["audit_valid"]:
                    raise ValueError("existing session audit is invalid; refusing artifact write")
                existing = connection.execute(
                    "SELECT artifact_type, payload_json, payload_digest "
                    "FROM research_artifacts WHERE session_id = ? AND artifact_id = ?",
                    (session_id, artifact_id),
                ).fetchone()
                if existing is not None:
                    if (
                        existing["artifact_type"] == artifact_type
                        and existing["payload_json"] == payload_json
                        and existing["payload_digest"] == payload_digest
                    ):
                        connection.execute("COMMIT")
                        return {"stored": False, "decision": "ALREADY_STORED",
                                "payload_digest": payload_digest}
                    raise ValueError("artifact ID is immutable and already has different content")
                connection.execute(
                    "INSERT INTO research_artifacts "
                    "(session_id, artifact_id, artifact_type, payload_json, payload_digest) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (session_id, artifact_id, artifact_type, payload_json, payload_digest),
                )
                connection.execute("COMMIT")
                return {"stored": True, "decision": "ARTIFACT_STORED",
                        "payload_digest": payload_digest}
            except Exception:
                connection.execute("ROLLBACK")
                raise

    def commit_checkpoint(
        self,
        session_id: str,
        checkpoint_payload: Mapping[str, Any],
        *,
        created_at: float,
    ) -> dict[str, Any]:
        """Atomically append a checkpoint event and its immutable state payload."""
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be non-empty")
        if not isinstance(checkpoint_payload, Mapping):
            raise TypeError("checkpoint_payload must be a mapping")
        if checkpoint_payload.get("schema") != "imia.research-session-checkpoint.v2":
            raise ValueError("unsupported checkpoint schema")
        if (
            isinstance(created_at, bool)
            or not isinstance(created_at, (int, float))
            or not math.isfinite(created_at)
        ):
            raise ValueError("created_at must be finite")
        payload = dict(checkpoint_payload)
        try:
            payload_json = canonical_bytes(payload).decode("utf-8")
            payload_digest = canonical_digest(payload)
        except (TypeError, ValueError) as exc:
            raise ValueError("checkpoint payload must be finite canonical JSON data") from exc

        with self._lock:
            connection = self._connection
            connection.execute("BEGIN IMMEDIATE")
            try:
                audit = self.verify_session(session_id)
                if not audit["audit_valid"]:
                    raise ValueError("existing session audit is invalid; refusing checkpoint")
                existing_checkpoint = connection.execute(
                    "SELECT checkpoint_id, event_sequence, event_digest, payload_digest, created_at "
                    "FROM research_checkpoints WHERE session_id = ? "
                    "ORDER BY event_sequence DESC LIMIT 1",
                    (session_id,),
                ).fetchone()
                latest_event = connection.execute(
                    "SELECT sequence FROM research_events WHERE session_id = ? "
                    "ORDER BY sequence DESC LIMIT 1",
                    (session_id,),
                ).fetchone()
                if (
                    existing_checkpoint is not None
                    and existing_checkpoint["payload_digest"] == payload_digest
                    and latest_event is not None
                    and int(latest_event["sequence"]) == int(existing_checkpoint["event_sequence"])
                ):
                    existing_event = connection.execute(
                        "SELECT sequence, event_type, payload_json, previous_digest, event_digest "
                        "FROM research_events WHERE session_id = ? AND sequence = ?",
                        (session_id, int(existing_checkpoint["event_sequence"])),
                    ).fetchone()
                    if existing_event is None:
                        raise ValueError("existing checkpoint event is missing")
                    event = {
                        "sequence": int(existing_event["sequence"]),
                        "event_type": existing_event["event_type"],
                        "payload": json.loads(existing_event["payload_json"]),
                        "previous_digest": existing_event["previous_digest"],
                        "event_digest": existing_event["event_digest"],
                    }
                    connection.execute("COMMIT")
                    return {
                        "checkpoint_id": existing_checkpoint["checkpoint_id"],
                        "event": event,
                        "payload_digest": payload_digest,
                        "event_sequence": int(existing_checkpoint["event_sequence"]),
                        "created_at": float(existing_checkpoint["created_at"]),
                        "decision": "ALREADY_STORED",
                    }
                previous = connection.execute(
                    "SELECT sequence, event_digest FROM research_events "
                    "WHERE session_id = ? ORDER BY sequence DESC LIMIT 1",
                    (session_id,),
                ).fetchone()
                sequence = 0 if previous is None else int(previous["sequence"]) + 1
                previous_digest = ZERO_DIGEST if previous is None else previous["event_digest"]
                checkpoint_id = f"{session_id}:checkpoint:{sequence}:{payload_digest[:16]}"
                event_payload = {
                    "checkpoint_id": checkpoint_id,
                    "checkpoint_digest": payload_digest,
                    "checkpoint_schema": payload["schema"],
                }
                unsigned_event = {
                    "sequence": sequence,
                    "event_type": "SESSION_CHECKPOINT_COMMITTED",
                    "payload": event_payload,
                    "previous_digest": previous_digest,
                }
                event = {
                    **unsigned_event,
                    "event_digest": canonical_digest(unsigned_event),
                }
                connection.execute(
                    "INSERT INTO research_events "
                    "(session_id, sequence, event_type, payload_json, previous_digest, event_digest) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (session_id, sequence, event["event_type"],
                     canonical_bytes(event_payload).decode("utf-8"),
                     previous_digest, event["event_digest"]),
                )
                connection.execute(
                    "INSERT INTO research_checkpoints "
                    "(session_id, checkpoint_id, event_sequence, event_digest, "
                    "payload_json, payload_digest, created_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (session_id, checkpoint_id, sequence, event["event_digest"],
                     payload_json, payload_digest, float(created_at)),
                )
                connection.execute("COMMIT")
                return {
                    "checkpoint_id": checkpoint_id,
                    "event": event,
                    "payload_digest": payload_digest,
                    "event_sequence": sequence,
                    "created_at": float(created_at),
                    "decision": "CHECKPOINT_COMMITTED",
                }
            except Exception:
                connection.execute("ROLLBACK")
                raise

    def latest_checkpoint(self, session_id: str) -> dict[str, Any] | None:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be non-empty")
        with self._lock:
            row = self._connection.execute(
                "SELECT checkpoint_id, event_sequence, event_digest, payload_json, "
                "payload_digest, created_at FROM research_checkpoints "
                "WHERE session_id = ? ORDER BY event_sequence DESC LIMIT 1",
                (session_id,),
            ).fetchone()
        if row is None:
            return None
        try:
            payload = json.loads(row["payload_json"])
            actual_digest = canonical_digest(payload)
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            raise ValueError("stored checkpoint payload is not valid canonical JSON") from exc
        if actual_digest != row["payload_digest"]:
            raise ValueError("stored checkpoint payload digest is invalid")
        if (
            not isinstance(payload, dict)
            or payload.get("schema") != "imia.research-session-checkpoint.v2"
        ):
            raise ValueError("stored checkpoint schema is unsupported")
        event = next(
            (item for item in self.events(session_id)
             if item["sequence"] == int(row["event_sequence"])),
            None,
        )
        if (
            event is None
            or event["event_type"] != "SESSION_CHECKPOINT_COMMITTED"
            or event["event_digest"] != row["event_digest"]
            or event["payload"].get("checkpoint_id") != row["checkpoint_id"]
            or event["payload"].get("checkpoint_digest") != row["payload_digest"]
        ):
            raise ValueError("checkpoint does not match its committed event-chain record")
        return {
            "checkpoint_id": row["checkpoint_id"],
            "event_sequence": int(row["event_sequence"]),
            "event_digest": row["event_digest"],
            "payload_digest": row["payload_digest"],
            "created_at": float(row["created_at"]),
            "payload": payload,
        }

    def events(self, session_id: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._connection.execute(
                "SELECT sequence, event_type, payload_json, previous_digest, event_digest "
                "FROM research_events WHERE session_id = ? ORDER BY sequence",
                (session_id,),
            ).fetchall()
        return [{
            "sequence": int(row["sequence"]), "event_type": row["event_type"],
            "payload": json.loads(row["payload_json"]),
            "previous_digest": row["previous_digest"], "event_digest": row["event_digest"],
        } for row in rows]

    def artifacts(self, session_id: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._connection.execute(
                "SELECT artifact_id, artifact_type, payload_json, payload_digest "
                "FROM research_artifacts WHERE session_id = ? ORDER BY artifact_id",
                (session_id,),
            ).fetchall()
        return [{
            "artifact_id": row["artifact_id"], "artifact_type": row["artifact_type"],
            "payload": json.loads(row["payload_json"]),
            "payload_digest": row["payload_digest"],
        } for row in rows]

    def verify_session(self, session_id: str) -> dict[str, Any]:
        records = self.events(session_id)
        previous = ZERO_DIGEST
        errors = []
        for index, event in enumerate(records):
            if event["sequence"] != index:
                errors.append(f"event sequence gap at {index}")
            if event["previous_digest"] != previous:
                errors.append(f"previous digest mismatch at sequence {index}")
            unsigned = {key: value for key, value in event.items() if key != "event_digest"}
            if canonical_digest(unsigned) != event["event_digest"]:
                errors.append(f"event digest mismatch at sequence {index}")
            previous = event["event_digest"]
        artifact_records = self.artifacts(session_id)
        for item in artifact_records:
            expected_artifact_digest = canonical_digest({
                "artifact_id": item["artifact_id"],
                "artifact_type": item["artifact_type"],
                "payload": item["payload"],
            })
            if expected_artifact_digest != item["payload_digest"]:
                errors.append(f"artifact digest mismatch: {item['artifact_id']}")
        with self._lock:
            checkpoint_rows = self._connection.execute(
                "SELECT checkpoint_id, event_sequence, event_digest, payload_json, payload_digest "
                "FROM research_checkpoints WHERE session_id = ? ORDER BY event_sequence",
                (session_id,),
            ).fetchall()
        event_by_sequence = {event["sequence"]: event for event in records}
        for row in checkpoint_rows:
            try:
                checkpoint_payload = json.loads(row["payload_json"])
                checkpoint_digest = canonical_digest(checkpoint_payload)
            except (TypeError, ValueError, json.JSONDecodeError):
                errors.append(f"checkpoint payload is invalid: {row['checkpoint_id']}")
                continue
            checkpoint_event = event_by_sequence.get(int(row["event_sequence"]))
            if checkpoint_digest != row["payload_digest"]:
                errors.append(f"checkpoint digest mismatch: {row['checkpoint_id']}")
            if (
                checkpoint_event is None
                or checkpoint_event["event_type"] != "SESSION_CHECKPOINT_COMMITTED"
                or checkpoint_event["event_digest"] != row["event_digest"]
                or checkpoint_event["payload"].get("checkpoint_id") != row["checkpoint_id"]
                or checkpoint_event["payload"].get("checkpoint_digest") != row["payload_digest"]
            ):
                errors.append(f"checkpoint event link mismatch: {row['checkpoint_id']}")
        return {
            "schema": SCHEMA, "session_id": session_id,
            "audit_valid": not errors, "event_count": len(records),
            "artifact_count": len(artifact_records), "checkpoint_count": len(checkpoint_rows),
            "errors": errors, "chain_head": previous,
        }

    def snapshot(self, session_id: str) -> dict[str, Any]:
        verification = self.verify_session(session_id)
        latest = self.latest_checkpoint(session_id) if verification["audit_valid"] else None
        return {
            **verification,
            "storage_engine": "SQLITE_WAL" if self.database_path != ":memory:" else "SQLITE_MEMORY",
            "latest_checkpoint": latest["checkpoint_id"] if latest is not None else None,
        }

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    def __enter__(self):
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: types.TracebackType | None,
    ) -> None:
        self.close()
