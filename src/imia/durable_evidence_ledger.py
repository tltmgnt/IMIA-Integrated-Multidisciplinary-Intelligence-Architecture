"""SQLite-backed append-only evidence ledger for TECT-X M2.4.

The ledger provides transactional event persistence, hash-chain verification,
revision snapshots, and caller-anchored anti-rollback checks. It does not
authenticate actors or prove that referenced artifacts are genuine.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


GENESIS_HASH = "0" * 64


class LedgerIntegrityError(RuntimeError):
    """Raised when persisted event history fails integrity verification."""


class ConcurrentLedgerUpdate(RuntimeError):
    """Raised when a caller's expected head does not match the persisted head."""


def _canonical(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("ledger payload must be finite JSON-compatible data") from exc


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


class DurableEvidenceLedger:
    """Durable SQLite event log with atomic append and verifiable revisions.

    Supply an externally retained `expected_head_hash` when verifying or
    appending if rollback of the entire database file is in the threat model.
    A hash chain stored only beside its events cannot detect restoration of an
    older, internally consistent database snapshot.
    """

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS ledger_events (
                    stream_id TEXT NOT NULL,
                    sequence INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL,
                    PRIMARY KEY (stream_id, sequence),
                    UNIQUE (stream_id, event_hash)
                );
                CREATE TABLE IF NOT EXISTS ledger_heads (
                    stream_id TEXT PRIMARY KEY,
                    sequence INTEGER NOT NULL,
                    event_hash TEXT NOT NULL
                );
                """
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database, timeout=30.0, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 30000")
        return connection

    @staticmethod
    def _validate_text(value: str, label: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{label} must be a non-empty string")

    def head(self, stream_id: str) -> dict[str, Any]:
        self._validate_text(stream_id, "stream_id")
        with self._connect() as connection:
            row = connection.execute(
                "SELECT sequence, event_hash FROM ledger_heads WHERE stream_id = ?",
                (stream_id,),
            ).fetchone()
        if row is None:
            return {"sequence": 0, "event_hash": GENESIS_HASH}
        return {"sequence": row["sequence"], "event_hash": row["event_hash"]}

    def append_event(
        self,
        stream_id: str,
        event_type: str,
        payload: Mapping[str, Any],
        *,
        expected_head_hash: str | None = None,
    ) -> dict[str, Any]:
        return self.append_events(
            stream_id, [(event_type, payload)], expected_head_hash=expected_head_hash
        )[0]

    def append_events(
        self,
        stream_id: str,
        events: Sequence[tuple[str, Mapping[str, Any]]],
        *,
        expected_head_hash: str | None = None,
    ) -> list[dict[str, Any]]:
        """Append a batch atomically; a failed item leaves no partial events."""
        self._validate_text(stream_id, "stream_id")
        if not isinstance(events, Sequence) or isinstance(events, (str, bytes)) or not events:
            raise ValueError("events must be a non-empty sequence")
        prepared: list[tuple[str, str]] = []
        for item in events:
            if not isinstance(item, tuple) or len(item) != 2:
                raise ValueError("each event must be an (event_type, payload) tuple")
            event_type, payload = item
            self._validate_text(event_type, "event_type")
            if not isinstance(payload, Mapping):
                raise ValueError("event payload must be a mapping")
            prepared.append((event_type, _canonical(dict(payload))))

        appended: list[dict[str, Any]] = []
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT sequence, event_hash FROM ledger_heads WHERE stream_id = ?",
                (stream_id,),
            ).fetchone()
            sequence = 0 if row is None else int(row["sequence"])
            previous_hash = GENESIS_HASH if row is None else str(row["event_hash"])
            if expected_head_hash is not None and expected_head_hash != previous_hash:
                connection.rollback()
                raise ConcurrentLedgerUpdate("ledger head differs from expected checkpoint")
            for event_type, payload_json in prepared:
                sequence += 1
                body = {
                    "stream_id": stream_id,
                    "sequence": sequence,
                    "event_type": event_type,
                    "payload": json.loads(payload_json),
                    "previous_hash": previous_hash,
                }
                event_hash = _digest(body)
                connection.execute(
                    """INSERT INTO ledger_events
                       (stream_id, sequence, event_type, payload_json, previous_hash, event_hash)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (stream_id, sequence, event_type, payload_json, previous_hash, event_hash),
                )
                appended.append({**body, "event_hash": event_hash})
                previous_hash = event_hash
            connection.execute(
                """INSERT INTO ledger_heads(stream_id, sequence, event_hash) VALUES (?, ?, ?)
                   ON CONFLICT(stream_id) DO UPDATE SET
                     sequence = excluded.sequence, event_hash = excluded.event_hash""",
                (stream_id, sequence, previous_hash),
            )
            connection.commit()
        return appended

    def create_revision(
        self,
        stream_id: str,
        revision_id: str,
        parent_revision_id: str | None,
        evidence_snapshot: Mapping[str, Any],
        actor: str,
        rationale: str,
        *,
        expected_head_hash: str | None = None,
    ) -> dict[str, Any]:
        """Atomically validate revision lineage and append its immutable snapshot."""
        self._validate_text(stream_id, "stream_id")
        for value, label in ((revision_id, "revision_id"), (actor, "actor"),
                             (rationale, "rationale")):
            self._validate_text(value, label)
        if parent_revision_id is not None:
            self._validate_text(parent_revision_id, "parent_revision_id")
        if not isinstance(evidence_snapshot, Mapping):
            raise ValueError("evidence_snapshot must be a mapping")
        snapshot = dict(evidence_snapshot)
        payload = {
            "revision_id": revision_id,
            "parent_revision_id": parent_revision_id,
            "evidence_snapshot": snapshot,
            "snapshot_sha256": _digest(snapshot),
            "actor": actor,
            "rationale": rationale,
        }
        payload_json = _canonical(payload)

        # Serialize competing revision writers so lineage checks and insertion
        # observe one transaction state and cannot race each other.
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            rows = connection.execute(
                """SELECT payload_json FROM ledger_events
                   WHERE stream_id = ? AND event_type = 'REVISION_CREATED'
                   ORDER BY sequence""",
                (stream_id,),
            ).fetchall()
            revisions: dict[str, dict[str, Any]] = {}
            for row in rows:
                existing = json.loads(row["payload_json"])
                existing_id = existing.get("revision_id")
                if not isinstance(existing_id, str) or existing_id in revisions:
                    connection.rollback()
                    raise LedgerIntegrityError("duplicate or malformed revision identifier")
                parent = existing.get("parent_revision_id")
                if parent is not None and parent not in revisions:
                    connection.rollback()
                    raise LedgerIntegrityError("revision parent is missing or out of order")
                revisions[existing_id] = existing
            if revision_id in revisions:
                connection.rollback()
                raise ValueError("revision_id already exists in this stream")
            if parent_revision_id is not None and parent_revision_id not in revisions:
                connection.rollback()
                raise ValueError("parent revision does not exist in this stream")

            head_row = connection.execute(
                "SELECT sequence, event_hash FROM ledger_heads WHERE stream_id = ?",
                (stream_id,),
            ).fetchone()
            sequence = 0 if head_row is None else int(head_row["sequence"])
            previous_hash = GENESIS_HASH if head_row is None else str(head_row["event_hash"])
            if expected_head_hash is not None and expected_head_hash != previous_hash:
                connection.rollback()
                raise ConcurrentLedgerUpdate("ledger head differs from expected checkpoint")
            sequence += 1
            body = {
                "stream_id": stream_id,
                "sequence": sequence,
                "event_type": "REVISION_CREATED",
                "payload": json.loads(payload_json),
                "previous_hash": previous_hash,
            }
            event_hash = _digest(body)
            connection.execute(
                """INSERT INTO ledger_events
                   (stream_id, sequence, event_type, payload_json, previous_hash, event_hash)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (stream_id, sequence, "REVISION_CREATED", payload_json, previous_hash, event_hash),
            )
            connection.execute(
                """INSERT INTO ledger_heads(stream_id, sequence, event_hash) VALUES (?, ?, ?)
                   ON CONFLICT(stream_id) DO UPDATE SET
                     sequence = excluded.sequence, event_hash = excluded.event_hash""",
                (stream_id, sequence, event_hash),
            )
            connection.commit()
        return {**body, "event_hash": event_hash}

    def verify(
        self, stream_id: str, *, expected_head_hash: str | None = None
    ) -> dict[str, Any]:
        """Verify sequence continuity, every event hash, head metadata, and optional anchor."""
        self._validate_text(stream_id, "stream_id")
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT sequence, event_type, payload_json, previous_hash, event_hash
                   FROM ledger_events WHERE stream_id = ? ORDER BY sequence""",
                (stream_id,),
            ).fetchall()
            head_row = connection.execute(
                "SELECT sequence, event_hash FROM ledger_heads WHERE stream_id = ?",
                (stream_id,),
            ).fetchone()
        previous_hash = GENESIS_HASH
        for expected_sequence, row in enumerate(rows, start=1):
            if row["sequence"] != expected_sequence:
                raise LedgerIntegrityError("event sequence is discontinuous")
            if row["previous_hash"] != previous_hash:
                raise LedgerIntegrityError("event previous-hash link is invalid")
            try:
                payload = json.loads(row["payload_json"])
            except (TypeError, json.JSONDecodeError) as exc:
                raise LedgerIntegrityError("event payload is not valid JSON") from exc
            body = {
                "stream_id": stream_id,
                "sequence": expected_sequence,
                "event_type": row["event_type"],
                "payload": payload,
                "previous_hash": previous_hash,
            }
            actual_hash = _digest(body)
            if actual_hash != row["event_hash"]:
                raise LedgerIntegrityError("event hash mismatch")
            previous_hash = actual_hash
        actual_sequence = len(rows)
        stored_sequence = 0 if head_row is None else int(head_row["sequence"])
        stored_hash = GENESIS_HASH if head_row is None else str(head_row["event_hash"])
        if stored_sequence != actual_sequence or stored_hash != previous_hash:
            raise LedgerIntegrityError("stored head does not match event history")
        if expected_head_hash is not None and expected_head_hash != previous_hash:
            raise LedgerIntegrityError("history does not match externally retained checkpoint")
        return {"sequence": actual_sequence, "event_hash": previous_hash, "valid": True}

    def reconstruct(self, stream_id: str) -> dict[str, Any]:
        """Rebuild ordered events and immutable revision index after verifying the chain."""
        integrity = self.verify(stream_id)
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT sequence, event_type, payload_json, previous_hash, event_hash
                   FROM ledger_events WHERE stream_id = ? ORDER BY sequence""",
                (stream_id,),
            ).fetchall()
        events = []
        revisions: dict[str, dict[str, Any]] = {}
        for row in rows:
            payload = json.loads(row["payload_json"])
            event = {
                "sequence": row["sequence"],
                "event_type": row["event_type"],
                "payload": payload,
                "previous_hash": row["previous_hash"],
                "event_hash": row["event_hash"],
            }
            events.append(event)
            if row["event_type"] == "REVISION_CREATED":
                revision_id = payload["revision_id"]
                if revision_id in revisions:
                    raise LedgerIntegrityError("duplicate revision identifier in event history")
                if _digest(payload["evidence_snapshot"]) != payload["snapshot_sha256"]:
                    raise LedgerIntegrityError("revision evidence snapshot hash mismatch")
                parent = payload["parent_revision_id"]
                if parent is not None and parent not in revisions:
                    raise LedgerIntegrityError("revision parent is missing or out of order")
                revisions[revision_id] = payload
        return {"stream_id": stream_id, "head": integrity, "events": events,
                "revisions": revisions}
