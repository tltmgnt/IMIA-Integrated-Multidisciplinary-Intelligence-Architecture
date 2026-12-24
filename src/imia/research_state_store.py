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
CHECKPOINT_SCHEMA = "imia.research-session-checkpoint.v1"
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
                    session_id TEXT PRIMARY KEY,
                    checkpoint_version INTEGER NOT NULL CHECK(checkpoint_version >= 1),
                    payload_json TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    event_count INTEGER NOT NULL CHECK(event_count >= 0),
                    chain_head TEXT NOT NULL,
                    artifact_count INTEGER NOT NULL CHECK(artifact_count >= 0)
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
        return {
            "schema": SCHEMA, "session_id": session_id,
            "audit_valid": not errors, "event_count": len(records),
            "artifact_count": len(artifact_records), "errors": errors,
            "chain_head": previous,
        }

    def snapshot(self, session_id: str) -> dict[str, Any]:
        verification = self.verify_session(session_id)
        return {
            **verification,
            "storage_engine": "SQLITE_WAL" if self.database_path != ":memory:" else "SQLITE_MEMORY",
        }

    def append_event_and_checkpoint(
        self,
        session_id: str,
        event: Mapping[str, Any],
        checkpoint: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Commit one event and its matching session checkpoint in a single SQLite transaction."""
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be non-empty")
        if not isinstance(event, Mapping) or not isinstance(checkpoint, Mapping):
            raise TypeError("event and checkpoint must be mappings")
        record = dict(event)
        checkpoint_record = dict(checkpoint)
        required = {"sequence", "event_type", "payload", "previous_digest", "event_digest"}
        if set(record) != required:
            raise ValueError("event must contain exactly the required hash-chain fields")
        if (
            checkpoint_record.get("schema") != CHECKPOINT_SCHEMA
            or checkpoint_record.get("version") != 1
            or checkpoint_record.get("session_id") != session_id
        ):
            raise ValueError("checkpoint schema, version, or session ID is invalid")
        integrity = checkpoint_record.get("store_integrity")
        if not isinstance(integrity, dict):
            raise TypeError("checkpoint store_integrity must be an object")
        sequence = record["sequence"]
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 0:
            raise ValueError("event sequence must be a non-negative integer")
        if not isinstance(record["event_type"], str) or not record["event_type"].strip():
            raise ValueError("event_type must be non-empty")
        if not isinstance(record["payload"], dict):
            raise TypeError("event payload must be a JSON object")
        if not _valid_digest(record["previous_digest"]) or not _valid_digest(record["event_digest"]):
            raise ValueError("event digests must be lowercase SHA-256 values")
        payload_json = canonical_bytes(record["payload"]).decode("utf-8")
        unsigned = {key: value for key, value in record.items() if key != "event_digest"}
        if canonical_digest(unsigned) != record["event_digest"]:
            raise ValueError("event_digest does not match event content")
        checkpoint_json = canonical_bytes(checkpoint_record).decode("utf-8")
        checkpoint_digest = canonical_digest(checkpoint_record)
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
                    existing_event = connection.execute(
                        "SELECT event_digest, payload_json, event_type, previous_digest "
                        "FROM research_events WHERE session_id = ? AND sequence = ?",
                        (session_id, sequence),
                    ).fetchone()
                    if (
                        existing_event is not None
                        and existing_event["event_digest"] == record["event_digest"]
                        and existing_event["payload_json"] == payload_json
                        and existing_event["event_type"] == record["event_type"]
                        and existing_event["previous_digest"] == record["previous_digest"]
                    ):
                        connection.execute("COMMIT")
                        return {"stored": False, "decision": "ALREADY_STORED"}
                    raise ValueError("conflicting event reuse at an existing sequence")
                if sequence != expected_sequence or record["previous_digest"] != expected_previous:
                    raise ValueError("event sequence or previous digest does not match stored chain head")
                connection.execute(
                    "INSERT INTO research_events "
                    "(session_id, sequence, event_type, payload_json, previous_digest, event_digest) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (session_id, sequence, record["event_type"], payload_json,
                     record["previous_digest"], record["event_digest"]),
                )
                verification = self.verify_session(session_id)
                if not verification["audit_valid"]:
                    raise ValueError("event append produced an invalid durable audit")
                expected = {
                    "event_count": verification["event_count"],
                    "chain_head": verification["chain_head"],
                    "artifact_count": verification["artifact_count"],
                }
                if integrity != expected:
                    raise ValueError("checkpoint does not match the event/artifact transaction state")
                existing = connection.execute(
                    "SELECT checkpoint_version, event_count, payload_digest "
                    "FROM research_checkpoints WHERE session_id = ?",
                    (session_id,),
                ).fetchone()
                if existing is not None:
                    if expected["event_count"] < int(existing["event_count"]):
                        raise ValueError("checkpoint cannot move backwards in the event chain")
                    if expected["event_count"] == int(existing["event_count"]):
                        raise ValueError("event append cannot replace a checkpoint at the same chain head")
                    version = int(existing["checkpoint_version"]) + 1
                else:
                    version = 1
                connection.execute(
                    "INSERT INTO research_checkpoints "
                    "(session_id, checkpoint_version, payload_json, payload_digest, "
                    "event_count, chain_head, artifact_count) VALUES (?, ?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(session_id) DO UPDATE SET "
                    "checkpoint_version=excluded.checkpoint_version, "
                    "payload_json=excluded.payload_json, payload_digest=excluded.payload_digest, "
                    "event_count=excluded.event_count, chain_head=excluded.chain_head, "
                    "artifact_count=excluded.artifact_count",
                    (session_id, version, checkpoint_json, checkpoint_digest,
                     expected["event_count"], expected["chain_head"], expected["artifact_count"]),
                )
                connection.execute("COMMIT")
                return {
                    "stored": True, "decision": "EVENT_AND_CHECKPOINT_COMMITTED",
                    "checkpoint_digest": checkpoint_digest, "checkpoint_version": version,
                }
            except Exception:
                connection.execute("ROLLBACK")
                raise

    def put_checkpoint(
        self, session_id: str, checkpoint: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Atomically retain a checkpoint bound to the exact current event/artifact state."""
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be non-empty")
        if not isinstance(checkpoint, Mapping):
            raise TypeError("checkpoint must be a mapping")
        record = dict(checkpoint)
        if (
            record.get("schema") != CHECKPOINT_SCHEMA
            or record.get("version") != 1
            or record.get("session_id") != session_id
        ):
            raise ValueError("checkpoint schema, version, or session ID is invalid")
        integrity = record.get("store_integrity")
        if not isinstance(integrity, dict):
            raise TypeError("checkpoint store_integrity must be an object")
        payload_json = canonical_bytes(record).decode("utf-8")
        payload_digest = canonical_digest(record)
        with self._lock:
            connection = self._connection
            connection.execute("BEGIN IMMEDIATE")
            try:
                verification = self.verify_session(session_id)
                if not verification["audit_valid"]:
                    raise ValueError("cannot checkpoint an invalid durable session")
                expected = {
                    "event_count": verification["event_count"],
                    "chain_head": verification["chain_head"],
                    "artifact_count": verification["artifact_count"],
                }
                if integrity != expected:
                    raise ValueError("checkpoint does not match current durable store state")
                existing = connection.execute(
                    "SELECT checkpoint_version, payload_digest, event_count "
                    "FROM research_checkpoints WHERE session_id = ?",
                    (session_id,),
                ).fetchone()
                if existing is not None:
                    if expected["event_count"] < int(existing["event_count"]):
                        raise ValueError("checkpoint cannot move backwards in the event chain")
                    if expected["event_count"] == int(existing["event_count"]):
                        if payload_digest == existing["payload_digest"]:
                            connection.execute("COMMIT")
                            return {
                                "stored": False, "decision": "ALREADY_CHECKPOINTED",
                                "checkpoint_digest": payload_digest,
                                "checkpoint_version": int(existing["checkpoint_version"]),
                            }
                        raise ValueError("conflicting checkpoint at the same event-chain head")
                    version = int(existing["checkpoint_version"]) + 1
                else:
                    version = 1
                connection.execute(
                    "INSERT INTO research_checkpoints "
                    "(session_id, checkpoint_version, payload_json, payload_digest, "
                    "event_count, chain_head, artifact_count) VALUES (?, ?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(session_id) DO UPDATE SET "
                    "checkpoint_version=excluded.checkpoint_version, "
                    "payload_json=excluded.payload_json, payload_digest=excluded.payload_digest, "
                    "event_count=excluded.event_count, chain_head=excluded.chain_head, "
                    "artifact_count=excluded.artifact_count",
                    (session_id, version, payload_json, payload_digest,
                     expected["event_count"], expected["chain_head"], expected["artifact_count"]),
                )
                connection.execute("COMMIT")
                return {
                    "stored": True, "decision": "CHECKPOINT_STORED",
                    "checkpoint_digest": payload_digest, "checkpoint_version": version,
                }
            except Exception:
                connection.execute("ROLLBACK")
                raise

    def get_checkpoint(self, session_id: str) -> dict[str, Any]:
        """Return only a checkpoint that exactly matches the current verified store head."""
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be non-empty")
        with self._lock:
            row = self._connection.execute(
                "SELECT checkpoint_version, payload_json, payload_digest, event_count, "
                "chain_head, artifact_count FROM research_checkpoints WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        if row is None:
            raise KeyError("no durable session checkpoint exists")
        try:
            checkpoint = json.loads(row["payload_json"])
        except (TypeError, ValueError) as exc:
            raise ValueError("stored checkpoint JSON is invalid") from exc
        if canonical_digest(checkpoint) != row["payload_digest"]:
            raise ValueError("stored checkpoint digest is invalid")
        if (
            not isinstance(checkpoint, dict)
            or checkpoint.get("schema") != CHECKPOINT_SCHEMA
            or checkpoint.get("version") != 1
            or checkpoint.get("session_id") != session_id
        ):
            raise ValueError("stored checkpoint schema or identity is invalid")
        verification = self.verify_session(session_id)
        if not verification["audit_valid"]:
            raise ValueError("durable session audit is invalid; checkpoint cannot be restored")
        if (
            verification["event_count"] != int(row["event_count"])
            or verification["chain_head"] != row["chain_head"]
            or verification["artifact_count"] != int(row["artifact_count"])
        ):
            raise ValueError("checkpoint is stale relative to the durable event/artifact store")
        if checkpoint.get("store_integrity") != {
            "event_count": int(row["event_count"]),
            "chain_head": row["chain_head"],
            "artifact_count": int(row["artifact_count"]),
        }:
            raise ValueError("checkpoint integrity binding is inconsistent")
        return {
            **checkpoint,
            "checkpoint_digest": row["payload_digest"],
            "checkpoint_version": int(row["checkpoint_version"]),
        }

    def backup_to(self, destination_path: str | Path) -> dict[str, str]:
        """Create a consistent SQLite backup, including committed WAL contents."""
        if (
            not isinstance(destination_path, (str, Path))
            or not str(destination_path).strip()
            or str(destination_path) == ":memory:"
        ):
            raise ValueError("destination_path must be a non-empty file path")
        destination = Path(destination_path).expanduser()
        if self.database_path != ":memory:" and (
            destination.resolve() == Path(self.database_path).resolve()
        ):
            raise ValueError("backup destination must differ from the source database")
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            raise FileExistsError("backup destination already exists")
        backup_connection = sqlite3.connect(str(destination))
        try:
            with self._lock:
                self._connection.backup(backup_connection)
            integrity = backup_connection.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity != "ok":
                raise RuntimeError("SQLite backup integrity check failed")
        finally:
            backup_connection.close()
        return {
            "backup_path": str(destination),
            "integrity_check": integrity,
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
