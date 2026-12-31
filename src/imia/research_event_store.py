"""SQLite-backed append-only persistence for research-session audit events.

Storage integrity is not scientific validation, source authentication, or proof.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
ZERO_DIGEST = "0" * 64


class ResearchEventStoreError(RuntimeError):
    """Base error for durable research event storage."""


class ResearchEventIntegrityError(ResearchEventStoreError):
    """Raised when persisted event history is inconsistent or tampered with."""


class ResearchEventIdentityConflictError(ResearchEventStoreError):
    """Raised when an append-only identity is reused with different evidence."""


def canonical_json(value: Any) -> str:
    """Serialize JSON deterministically and reject NaN/Infinity."""
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("event data must be finite canonical JSON") from exc


def event_digest(event: Mapping[str, Any]) -> str:
    """Hash an event excluding its event_digest field."""
    payload = {key: value for key, value in event.items() if key != "event_digest"}
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


class ResearchEventStore:
    """Append-only SQLite event store using WAL and a verified per-session hash chain.

    Each append atomically inserts an event and advances a separately stored session
    head. The head detects deletion/truncation of a valid suffix as well as reordering.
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

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = FULL")
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, SCHEMA_VERSION):
                raise ResearchEventStoreError(
                    f"unsupported event-store schema version: {version}"
                )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS session_heads (
                    session_id TEXT PRIMARY KEY,
                    event_count INTEGER NOT NULL CHECK(event_count >= 0),
                    head_digest TEXT NOT NULL
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS research_events (
                    session_id TEXT NOT NULL,
                    sequence INTEGER NOT NULL CHECK(sequence >= 0),
                    event_json TEXT NOT NULL,
                    event_digest TEXT NOT NULL,
                    PRIMARY KEY(session_id, sequence),
                    FOREIGN KEY(session_id) REFERENCES session_heads(session_id)
                )"""
            )
            connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def append_event(self, session_id: str, event: Mapping[str, Any]) -> None:
        """Atomically append one event; retained for backwards compatibility."""
        self.append_events(session_id, [event])

    def append_event_once(
        self,
        session_id: str,
        event: Mapping[str, Any],
        *,
        identity_field: str = "atomic_identity",
        fingerprint_field: str = "record_fingerprint",
    ) -> tuple[dict[str, Any], bool]:
        """Atomically append an event once for a stable identity.

        The identity lookup, conflict comparison, hash-chain validation, event
        insert, and session-head update share one BEGIN IMMEDIATE transaction.
        Returns (stored_event, replayed). A reused identity with a different
        fingerprint raises ResearchEventIdentityConflictError.
        """
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id is required")
        stable = json.loads(canonical_json(dict(event)))
        required = {"sequence", "event_type", "payload", "previous_digest", "event_digest"}
        if not isinstance(stable, dict) or set(stable) != required:
            raise ValueError("event fields do not match the audit-event schema")
        if not isinstance(stable["event_type"], str) or not stable["event_type"]:
            raise ValueError("event_type is required")
        if not isinstance(stable["payload"], dict):
            raise TypeError("event payload must be an object")
        identity = stable["payload"].get(identity_field)
        fingerprint = stable["payload"].get(fingerprint_field)
        if not isinstance(identity, str) or not identity:
            raise ValueError(f"{identity_field} is required")
        if not isinstance(fingerprint, str) or not fingerprint:
            raise ValueError(f"{fingerprint_field} is required")
        if stable["event_digest"] != event_digest(stable):
            raise ResearchEventIntegrityError("event digest does not match its payload")

        with self._connection() as connection:
            connection.execute("PRAGMA synchronous = FULL")
            connection.execute("BEGIN IMMEDIATE")
            head = connection.execute(
                "SELECT event_count, head_digest FROM session_heads WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            rows = connection.execute(
                """SELECT sequence, event_json, event_digest FROM research_events
                   WHERE session_id = ? ORDER BY sequence""",
                (session_id,),
            ).fetchall()
            events = []
            previous = ZERO_DIGEST
            for index, row in enumerate(rows):
                try:
                    existing = json.loads(row["event_json"])
                except (TypeError, ValueError) as exc:
                    raise ResearchEventIntegrityError("stored event JSON is invalid") from exc
                if (
                    row["sequence"] != index
                    or existing.get("sequence") != index
                    or existing.get("previous_digest") != previous
                ):
                    raise ResearchEventIntegrityError("stored event history is inconsistent")
                digest = event_digest(existing)
                if existing.get("event_digest") != digest or row["event_digest"] != digest:
                    raise ResearchEventIntegrityError("stored event digest is invalid")
                previous = digest
                events.append(existing)
            if head is None:
                if events:
                    raise ResearchEventIntegrityError("event rows exist without a session head")
            elif len(events) != head["event_count"] or previous != head["head_digest"]:
                raise ResearchEventIntegrityError("stored session head does not match event history")

            matches = [
                existing for existing in events
                if existing.get("event_type") == stable["event_type"]
                and existing.get("payload", {}).get(identity_field) == identity
            ]
            if len(matches) > 1:
                raise ResearchEventIntegrityError("duplicate append-only identities in event history")
            if matches:
                existing = matches[0]
                if existing["payload"].get(fingerprint_field) != fingerprint:
                    raise ResearchEventIdentityConflictError(
                        "append-only identity reused with conflicting evidence"
                    )
                return existing, True

            expected_sequence = len(events)
            expected_previous = previous if events else ZERO_DIGEST
            if stable["sequence"] != expected_sequence:
                raise ResearchEventIntegrityError(
                    f"expected sequence {expected_sequence}, got {stable['sequence']}"
                )
            if stable["previous_digest"] != expected_previous:
                raise ResearchEventIntegrityError("event does not extend the stored hash chain")
            connection.execute(
                """INSERT INTO session_heads(session_id, event_count, head_digest)
                   VALUES (?, 0, ?)
                   ON CONFLICT(session_id) DO NOTHING""",
                (session_id, ZERO_DIGEST),
            )
            connection.execute(
                """INSERT INTO research_events(session_id, sequence, event_json, event_digest)
                   VALUES (?, ?, ?, ?)""",
                (session_id, stable["sequence"], canonical_json(stable),
                 stable["event_digest"]),
            )
            connection.execute(
                """UPDATE session_heads SET event_count = ?, head_digest = ?
                   WHERE session_id = ?""",
                (expected_sequence + 1, stable["event_digest"], session_id),
            )
        return stable, False

    def append_events(
        self, session_id: str, events: list[Mapping[str, Any]],
    ) -> None:
        """Atomically append a contiguous batch of hash-chained events.

        Either every event and the session head update commit, or none do. This
        supports state transitions whose authorization intent and terminal result
        must never be visible as a partially committed pair.
        """
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id is required")
        if not isinstance(events, list) or not events:
            raise ValueError("events must be a non-empty list")
        stable_events = [json.loads(canonical_json(dict(event))) for event in events]
        required = {"sequence", "event_type", "payload", "previous_digest", "event_digest"}
        for stable in stable_events:
            if not isinstance(stable, dict) or set(stable) != required:
                raise ValueError("event fields do not match the audit-event schema")
            if (isinstance(stable["sequence"], bool)
                    or not isinstance(stable["sequence"], int)
                    or stable["sequence"] < 0):
                raise ValueError("event sequence must be a non-negative integer")
            if not isinstance(stable["event_type"], str) or not stable["event_type"]:
                raise ValueError("event_type is required")
            if not isinstance(stable["payload"], dict):
                raise TypeError("event payload must be an object")
            if stable["event_digest"] != event_digest(stable):
                raise ResearchEventIntegrityError("event digest does not match its payload")

        with self._connection() as connection:
            connection.execute("PRAGMA synchronous = FULL")
            connection.execute("BEGIN IMMEDIATE")
            head = connection.execute(
                "SELECT event_count, head_digest FROM session_heads WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            expected_sequence = head["event_count"] if head else 0
            expected_previous = head["head_digest"] if head else ZERO_DIGEST
            for offset, stable in enumerate(stable_events):
                if stable["sequence"] != expected_sequence + offset:
                    raise ResearchEventIntegrityError(
                        f"expected sequence {expected_sequence + offset}, got {stable['sequence']}"
                    )
                if stable["previous_digest"] != expected_previous:
                    raise ResearchEventIntegrityError("event does not extend the stored hash chain")
                expected_previous = stable["event_digest"]
            connection.execute(
                """INSERT INTO session_heads(session_id, event_count, head_digest)
                   VALUES (?, 0, ?)
                   ON CONFLICT(session_id) DO NOTHING""",
                (session_id, ZERO_DIGEST),
            )
            for stable in stable_events:
                connection.execute(
                    """INSERT INTO research_events(session_id, sequence, event_json, event_digest)
                       VALUES (?, ?, ?, ?)""",
                    (session_id, stable["sequence"], canonical_json(stable),
                     stable["event_digest"]),
                )
            connection.execute(
                """UPDATE session_heads SET event_count = ?, head_digest = ?
                   WHERE session_id = ?""",
                (expected_sequence + len(stable_events), expected_previous, session_id),
            )

    def reconcile_session(self, session_id: str) -> dict[str, Any]:
        """Diagnose persisted session consistency without changing any stored bytes.

        A non-clean result is quarantined for operator-led recovery. This method
        intentionally does not rebuild heads, delete rows, or choose a source of truth.
        """
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id is required")
        with self._connection() as connection:
            # Pin both reads to one SQLite snapshot. Without an explicit read
            # transaction, a concurrent WAL commit between these SELECTs can
            # make a valid new event appear without its matching session head.
            connection.execute("BEGIN")
            head = connection.execute(
                "SELECT event_count, head_digest FROM session_heads WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            rows = connection.execute(
                """SELECT sequence, event_json, event_digest FROM research_events
                   WHERE session_id = ? ORDER BY sequence""",
                (session_id,),
            ).fetchall()

        issues: list[str] = []
        if head is None and not rows:
            return {
                "session_id": session_id,
                "status": "EMPTY",
                "event_rows": 0,
                "declared_event_count": None,
                "verified_prefix_count": 0,
                "computed_head_digest": ZERO_DIGEST,
                "stored_head_digest": None,
                "issues": [],
                "recovery_action": "NONE_REQUIRED",
                "storage_mutated": False,
                "scientific_truth_established": False,
            }
        if head is None:
            issues.append("MISSING_SESSION_HEAD")
        previous = ZERO_DIGEST
        verified_prefix = 0
        for index, row in enumerate(rows):
            if row["sequence"] != index:
                issues.append("SEQUENCE_GAP_OR_REORDER")
                break
            try:
                event = json.loads(row["event_json"])
            except (TypeError, ValueError):
                issues.append("INVALID_EVENT_JSON")
                break
            if not isinstance(event, dict):
                issues.append("INVALID_EVENT_SHAPE")
                break
            if event.get("sequence") != index:
                issues.append("EVENT_SEQUENCE_MISMATCH")
                break
            if event.get("previous_digest") != previous:
                issues.append("PREVIOUS_DIGEST_MISMATCH")
                break
            try:
                computed = event_digest(event)
            except (TypeError, ValueError):
                issues.append("NON_CANONICAL_EVENT")
                break
            if event.get("event_digest") != computed or row["event_digest"] != computed:
                issues.append("EVENT_DIGEST_MISMATCH")
                break
            previous = computed
            verified_prefix += 1

        if head is not None:
            if len(rows) != head["event_count"]:
                issues.append("EVENT_COUNT_HEAD_MISMATCH")
            if previous != head["head_digest"]:
                issues.append("HEAD_DIGEST_MISMATCH")
        issues = list(dict.fromkeys(issues))
        return {
            "session_id": session_id,
            "status": "CLEAN" if not issues else "INCONSISTENT",
            "event_rows": len(rows),
            "declared_event_count": head["event_count"] if head is not None else None,
            "verified_prefix_count": verified_prefix,
            "computed_head_digest": previous,
            "stored_head_digest": head["head_digest"] if head is not None else None,
            "issues": issues,
            "recovery_action": "NONE_REQUIRED" if not issues else "QUARANTINE_READ_ONLY",
            "storage_mutated": False,
            "scientific_truth_established": False,
        }

    def read_events(self, session_id: str) -> list[dict[str, Any]]:
        """Read and fully verify a session history; inconsistent data raises."""
        with self._connection() as connection:
            # Keep the head and event rows on the same WAL read snapshot.
            connection.execute("BEGIN")
            head = connection.execute(
                "SELECT event_count, head_digest FROM session_heads WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            rows = connection.execute(
                """SELECT sequence, event_json, event_digest FROM research_events
                   WHERE session_id = ? ORDER BY sequence""",
                (session_id,),
            ).fetchall()
        if head is None:
            if rows:
                raise ResearchEventIntegrityError(
                    "event rows exist without a session head"
                )
            return []
        events = []
        previous = ZERO_DIGEST
        for index, row in enumerate(rows):
            try:
                event = json.loads(row["event_json"])
            except (TypeError, ValueError) as exc:
                raise ResearchEventIntegrityError("stored event JSON is invalid") from exc
            if row["sequence"] != index or event.get("sequence") != index:
                raise ResearchEventIntegrityError("event sequence is missing or reordered")
            if event.get("previous_digest") != previous:
                raise ResearchEventIntegrityError("event hash-chain link is invalid")
            digest = event_digest(event)
            if (event.get("event_digest") != digest or row["event_digest"] != digest):
                raise ResearchEventIntegrityError("stored event digest is invalid")
            previous = digest
            events.append(event)
        if len(events) != head["event_count"] or previous != head["head_digest"]:
            raise ResearchEventIntegrityError("stored session head does not match event history")
        return events

    def verify(self, session_id: str) -> dict[str, Any]:
        """Return integrity evidence without interpreting scientific content."""
        events = self.read_events(session_id)
        with self._connection() as connection:
            check = connection.execute("PRAGMA quick_check").fetchone()[0]
        if check != "ok":
            raise ResearchEventIntegrityError(f"SQLite quick_check failed: {check}")
        return {
            "session_id": session_id,
            "valid": True,
            "event_count": len(events),
            "head_digest": events[-1]["event_digest"] if events else ZERO_DIGEST,
            "sqlite_quick_check": check,
            "scientific_truth_established": False,
            "source_authenticity_established": False,
        }

    def list_sessions(self) -> list[str]:
        """List sessions with durable event history."""
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT session_id FROM session_heads ORDER BY session_id"
            ).fetchall()
        return [row["session_id"] for row in rows]
