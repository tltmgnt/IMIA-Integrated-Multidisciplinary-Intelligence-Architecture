"""Durable append-only SQLite storage for versioned trust-root records.

The store persists public-key references and lifecycle metadata only. It never
stores key material or performs signature verification. Its local hash chain
detects inconsistent edits/truncation relative to the stored head; production
anti-rollback still requires an independently retained or authenticated head.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

from imia.trust_roots import TrustRootRecord, TrustRootRegistry

SCHEMA_VERSION = 1
ZERO_DIGEST = "0" * 64
EVENT_TYPE = "TRUST_ROOT_REGISTERED"


class TrustRootStoreError(RuntimeError):
    """Base error for durable trust-root storage."""


class TrustRootStoreIntegrityError(TrustRootStoreError):
    """Raised when persisted trust-root history is inconsistent."""


def _canonical(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("trust-root event must be finite canonical JSON") from exc


def _event_digest(event: dict[str, Any]) -> str:
    payload = {key: value for key, value in event.items() if key != "event_digest"}
    return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


class DurableTrustRootStore:
    """SQLite-backed append-only trust-root registry with a verified hash chain.

    The SQLite head detects suffix deletion and reordering relative to the
    persisted head. It is not an external trust anchor: an administrator able
    to rewrite both event rows and the head can replace local history.
    """

    def __init__(self, database: str | Path, *, timeout: float = 5.0) -> None:
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
            raise ValueError("timeout must be a positive number")
        self.database = Path(database)
        self.timeout = float(timeout)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database, timeout=self.timeout)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = FULL")
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, SCHEMA_VERSION):
                raise TrustRootStoreError(f"unsupported trust-root store schema: {version}")
            connection.execute(
                """CREATE TABLE IF NOT EXISTS trust_root_heads (
                    store_id TEXT PRIMARY KEY,
                    event_count INTEGER NOT NULL CHECK(event_count >= 0),
                    head_digest TEXT NOT NULL
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS trust_root_events (
                    store_id TEXT NOT NULL,
                    sequence INTEGER NOT NULL CHECK(sequence >= 0),
                    event_json TEXT NOT NULL,
                    event_digest TEXT NOT NULL,
                    PRIMARY KEY(store_id, sequence),
                    FOREIGN KEY(store_id) REFERENCES trust_root_heads(store_id)
                )"""
            )
            connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    @staticmethod
    def _read_registry(
        connection: sqlite3.Connection, store_id: str,
    ) -> tuple[TrustRootRegistry, list[dict[str, Any]], str]:
        head = connection.execute(
            "SELECT event_count, head_digest FROM trust_root_heads WHERE store_id = ?",
            (store_id,),
        ).fetchone()
        if head is None:
            return TrustRootRegistry(), [], ZERO_DIGEST
        rows = connection.execute(
            """SELECT sequence, event_json, event_digest FROM trust_root_events
               WHERE store_id = ? ORDER BY sequence""",
            (store_id,),
        ).fetchall()
        registry = TrustRootRegistry()
        events: list[dict[str, Any]] = []
        previous = ZERO_DIGEST
        for index, row in enumerate(rows):
            try:
                event = json.loads(row["event_json"])
            except (TypeError, ValueError) as exc:
                raise TrustRootStoreIntegrityError("stored event JSON is invalid") from exc
            required = {"sequence", "event_type", "record", "previous_digest", "event_digest"}
            if set(event) != required:
                raise TrustRootStoreIntegrityError("stored event fields do not match schema")
            if row["sequence"] != index or event["sequence"] != index:
                raise TrustRootStoreIntegrityError(
                    "trust-root event sequence is missing or reordered"
                )
            if event["event_type"] != EVENT_TYPE or event["previous_digest"] != previous:
                raise TrustRootStoreIntegrityError("trust-root event chain link is invalid")
            digest = _event_digest(event)
            if event["event_digest"] != digest or row["event_digest"] != digest:
                raise TrustRootStoreIntegrityError("trust-root event digest is invalid")
            record_data = event["record"]
            if not isinstance(record_data, dict):
                raise TrustRootStoreIntegrityError("trust-root record payload must be an object")
            record_data = dict(record_data)
            record_data["algorithms"] = tuple(record_data.get("algorithms", ()))
            try:
                registry.register(TrustRootRecord(**record_data))
            except (TypeError, ValueError) as exc:
                raise TrustRootStoreIntegrityError(
                    f"trust-root record replay failed: {exc}"
                ) from exc
            previous = digest
            events.append(event)
        if len(events) != head["event_count"] or previous != head["head_digest"]:
            raise TrustRootStoreIntegrityError(
                "stored trust-root head does not match event history"
            )
        return registry, events, previous

    def register(self, store_id: str, record: TrustRootRecord) -> dict[str, Any]:
        """Atomically append one validated trust-root version."""
        if not isinstance(store_id, str) or not store_id.strip():
            raise ValueError("store_id is required")
        if not isinstance(record, TrustRootRecord):
            raise TypeError("record must be a TrustRootRecord")
        errors = record.validate()
        if errors:
            raise ValueError("invalid trust-root record: " + "; ".join(errors))
        record_data = record.to_dict()
        with self._connect() as connection:
            connection.execute("PRAGMA synchronous = FULL")
            connection.execute("BEGIN IMMEDIATE")
            registry, events, previous = self._read_registry(connection, store_id)
            # Reuse the in-memory registry's version sequencing and duplicate checks.
            record_sha256 = registry.register(record)
            sequence = len(events)
            event = {
                "sequence": sequence,
                "event_type": EVENT_TYPE,
                "record": record_data,
                "previous_digest": previous,
            }
            event["event_digest"] = _event_digest(event)
            connection.execute(
                """INSERT INTO trust_root_heads(store_id, event_count, head_digest)
                   VALUES (?, 0, ?)
                   ON CONFLICT(store_id) DO NOTHING""",
                (store_id, ZERO_DIGEST),
            )
            connection.execute(
                """INSERT INTO trust_root_events(store_id, sequence, event_json, event_digest)
                   VALUES (?, ?, ?, ?)""",
                (store_id, sequence, _canonical(event), event["event_digest"]),
            )
            connection.execute(
                """UPDATE trust_root_heads SET event_count = ?, head_digest = ?
                   WHERE store_id = ?""",
                (sequence + 1, event["event_digest"], store_id),
            )
        return {
            "accepted": True,
            "store_id": store_id,
            "sequence": sequence,
            "record_sha256": record_sha256,
            "event_digest": event["event_digest"],
        }

    def registry(self, store_id: str) -> TrustRootRegistry:
        """Reconstruct and return a verified in-memory registry projection."""
        if not isinstance(store_id, str) or not store_id.strip():
            raise ValueError("store_id is required")
        with self._connect() as connection:
            registry, _, _ = self._read_registry(connection, store_id)
        return registry

    def resolve(self, store_id: str, trust_root_id: str, version: int,
                algorithm: str, *, credential_issued_at: str,
                verification_time: str | None = None) -> dict[str, Any]:
        """Resolve through a freshly reconstructed, integrity-checked registry."""
        return self.registry(store_id).resolve(
            trust_root_id, version, algorithm,
            credential_issued_at=credential_issued_at,
            verification_time=verification_time,
        )

    def verify(self, store_id: str) -> dict[str, Any]:
        """Verify local chain integrity; this is not external authentication."""
        with self._connect() as connection:
            registry, events, head = self._read_registry(connection, store_id)
            check = connection.execute("PRAGMA quick_check").fetchone()[0]
        if check != "ok":
            raise TrustRootStoreIntegrityError(f"SQLite quick_check failed: {check}")
        return {
            "store_id": store_id,
            "valid": True,
            "event_count": len(events),
            "trust_root_count": len(registry.to_dict()["records"]),
            "head_digest": head,
            "sqlite_quick_check": check,
            "external_head_anchor_required": True,
            "registry_authority_authenticated": False,
            "trusted_timestamp_established": False,
            "key_material_stored": False,
            "signature_verification_performed": False,
        }

    def snapshot(self, store_id: str) -> dict[str, Any]:
        """Return a deterministic export plus the local head for external anchoring."""
        with self._connect() as connection:
            registry, events, head = self._read_registry(connection, store_id)
        return {
            "schema": "imia.durable-trust-root-snapshot.v1",
            "store_id": store_id,
            "event_count": len(events),
            "head_digest": head,
            "registry": registry.to_dict(),
            "external_signature": None,
            "external_anchor_required": True,
        }
