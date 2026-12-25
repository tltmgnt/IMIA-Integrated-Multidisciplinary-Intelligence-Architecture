"""Durable worker-dispatch intent and execution-receipt ledger.

This ledger records protocol progress. It does not dispatch work, prove that an
external effect occurred, or provide exactly-once semantics for a non-idempotent
worker. The worker must durably deduplicate the supplied idempotency key.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = "imia.research-task-dispatch.v1"
RECEIPT_SCHEMA = "imia.worker-execution-receipt.v1"
ZERO_DIGEST = "0" * 64
_STATES = ("DISPATCH_INTENT", "WORKER_ACCEPTED", "EFFECT_COMMITTED", "RECEIPT_RECORDED")


class ResearchExecutionError(RuntimeError):
    """Base error for durable task execution protocol failures."""


class ResearchExecutionIntegrityError(ResearchExecutionError):
    """Raised when dispatch identity, event history, or receipt bindings conflict."""


def _canonical(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("execution data must be finite canonical JSON") from exc


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def worker_idempotency_key(session_id: str, task_id: str, attempt: int) -> str:
    """Return a stable worker deduplication key for one authorized task attempt."""
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id is required")
    if not isinstance(task_id, str) or not task_id.strip():
        raise ValueError("task_id is required")
    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt < 1:
        raise ValueError("attempt must be a positive integer")
    return hashlib.sha256(_canonical([session_id, task_id, attempt]).encode("utf-8")).hexdigest()


class ResearchExecutionLedger:
    """SQLite ledger for intent -> acceptance -> effect -> receipt transitions."""

    def __init__(self, database: str | Path, *, timeout: float = 5.0) -> None:
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
            raise ValueError("timeout must be positive")
        self.database = Path(database)
        self.timeout = float(timeout)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database, timeout=self.timeout)
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    @contextmanager
    def _connection(self):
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
            connection.execute(
                """CREATE TABLE IF NOT EXISTS research_task_dispatches (
                    session_id TEXT NOT NULL,
                    task_id TEXT NOT NULL,
                    attempt INTEGER NOT NULL CHECK(attempt >= 1),
                    idempotency_key TEXT NOT NULL UNIQUE,
                    authorized_start_digest TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN (
                        'DISPATCH_INTENT', 'WORKER_ACCEPTED',
                        'EFFECT_COMMITTED', 'RECEIPT_RECORDED'
                    )),
                    worker_id TEXT,
                    effect_digest TEXT,
                    receipt_json TEXT,
                    receipt_digest TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY(session_id, task_id, attempt)
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS research_task_dispatch_events (
                    session_id TEXT NOT NULL,
                    task_id TEXT NOT NULL,
                    attempt INTEGER NOT NULL,
                    sequence INTEGER NOT NULL CHECK(sequence >= 0),
                    event_json TEXT NOT NULL,
                    event_digest TEXT NOT NULL,
                    PRIMARY KEY(session_id, task_id, attempt, sequence)
                )"""
            )

    def _authorized_start_digest(
        self, connection: sqlite3.Connection, session_id: str, task_id: str, attempt: int,
    ) -> str:
        head = connection.execute(
            "SELECT event_count, head_digest FROM session_heads WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        rows = connection.execute(
            "SELECT event_json, event_digest FROM research_events WHERE session_id = ? ORDER BY sequence",
            (session_id,),
        ).fetchall()
        previous = ZERO_DIGEST
        matched_digest = None
        for index, (event_json, digest) in enumerate(rows):
            try:
                event = json.loads(event_json)
            except (TypeError, ValueError) as exc:
                raise ResearchExecutionIntegrityError("session event JSON is invalid") from exc
            payload = event.get("payload", {})
            calculated = _digest({
                key: value for key, value in event.items() if key != "event_digest"
            })
            if (
                event.get("sequence") != index
                or event.get("previous_digest") != previous
                or event.get("event_digest") != calculated
                or digest != calculated
            ):
                raise ResearchExecutionIntegrityError("session event chain is invalid")
            previous = calculated
            if (
                event.get("event_type") == "TASK_START_AUTHORIZED"
                and isinstance(payload, dict)
                and payload.get("task_id") == task_id
                and payload.get("attempt") == attempt
                and payload.get("adapter_dispatched") is False
                and payload.get("external_effect_started") is False
            ):
                matched_digest = digest
        if (
            (head is None and rows)
            or (head is not None and (head[0] != len(rows) or head[1] != previous))
        ):
            raise ResearchExecutionIntegrityError("session event head does not match its history")
        if matched_digest is not None:
            return matched_digest
        raise ResearchExecutionIntegrityError(
            "dispatch intent requires a matching durable TASK_START_AUTHORIZED event"
        )

    def _append_event(
        self, connection: sqlite3.Connection, session_id: str, task_id: str,
        attempt: int, event_type: str, payload: dict[str, Any],
    ) -> None:
        previous_row = connection.execute(
            """SELECT event_digest FROM research_task_dispatch_events
               WHERE session_id = ? AND task_id = ? AND attempt = ?
               ORDER BY sequence DESC LIMIT 1""",
            (session_id, task_id, attempt),
        ).fetchone()
        sequence = 0
        previous = ZERO_DIGEST
        if previous_row is not None:
            previous = previous_row[0]
            sequence_row = connection.execute(
                """SELECT MAX(sequence) FROM research_task_dispatch_events
                   WHERE session_id = ? AND task_id = ? AND attempt = ?""",
                (session_id, task_id, attempt),
            ).fetchone()
            sequence = int(sequence_row[0]) + 1
        event = {
            "schema": SCHEMA, "session_id": session_id, "task_id": task_id,
            "attempt": attempt, "sequence": sequence, "event_type": event_type,
            "payload": payload, "previous_digest": previous,
        }
        digest = _digest(event)
        event["event_digest"] = digest
        connection.execute(
            """INSERT INTO research_task_dispatch_events
               (session_id, task_id, attempt, sequence, event_json, event_digest)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (session_id, task_id, attempt, sequence, _canonical(event), digest),
        )

    def prepare_dispatch(
        self, session_id: str, task_id: str, attempt: int, payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Persist intent before transport; repeated identical calls are idempotent."""
        key = worker_idempotency_key(session_id, task_id, attempt)
        if not isinstance(payload, dict):
            raise TypeError("payload must be an object")
        payload_json = _canonical(payload)
        payload_digest = _digest(payload)
        now = _now()
        with self._connection() as connection:
            connection.execute("PRAGMA synchronous = FULL")
            connection.execute("BEGIN IMMEDIATE")
            start_digest = self._authorized_start_digest(connection, session_id, task_id, attempt)
            row = connection.execute(
                """SELECT idempotency_key, payload_digest, authorized_start_digest
                   FROM research_task_dispatches
                   WHERE session_id = ? AND task_id = ? AND attempt = ?""",
                (session_id, task_id, attempt),
            ).fetchone()
            if row is not None:
                if row != (key, payload_digest, start_digest):
                    raise ResearchExecutionIntegrityError(
                        "existing dispatch identity or payload conflicts with retry"
                    )
                return self.get_dispatch(session_id, task_id, attempt, connection=connection)
            connection.execute(
                """INSERT INTO research_task_dispatches
                   (session_id, task_id, attempt, idempotency_key,
                    authorized_start_digest, payload_json, payload_digest,
                    status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'DISPATCH_INTENT', ?, ?)""",
                (session_id, task_id, attempt, key, start_digest,
                 payload_json, payload_digest, now, now),
            )
            self._append_event(connection, session_id, task_id, attempt, "DISPATCH_INTENT_RECORDED", {
                "idempotency_key": key, "authorized_start_digest": start_digest,
                "payload_digest": payload_digest,
            })
            return self.get_dispatch(session_id, task_id, attempt, connection=connection)

    def _transition(
        self, session_id: str, task_id: str, attempt: int, *,
        expected: str, target: str, event_type: str, updates: dict[str, Any],
        idempotency_check: dict[str, Any],
    ) -> dict[str, Any]:
        with self._connection() as connection:
            connection.execute("PRAGMA synchronous = FULL")
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                """SELECT status, worker_id, effect_digest, receipt_digest, idempotency_key
                   FROM research_task_dispatches
                   WHERE session_id = ? AND task_id = ? AND attempt = ?""",
                (session_id, task_id, attempt),
            ).fetchone()
            if row is None:
                raise KeyError("dispatch intent does not exist")
            status, worker_id, effect_digest, receipt_digest, key = row
            if key != idempotency_check["idempotency_key"]:
                raise ResearchExecutionIntegrityError("idempotency key does not match dispatch intent")
            if _STATES.index(status) >= _STATES.index(target):
                for field, expected_value in idempotency_check.items():
                    if field == "idempotency_key":
                        continue
                    actual = {
                        "worker_id": worker_id, "effect_digest": effect_digest,
                        "receipt_digest": receipt_digest,
                    }.get(field)
                    if actual != expected_value:
                        raise ResearchExecutionIntegrityError("conflicting replay for completed transition")
                return self.get_dispatch(session_id, task_id, attempt, connection=connection)
            if status != expected:
                raise ResearchExecutionIntegrityError(
                    f"invalid dispatch transition: expected {expected}, found {status}"
                )
            assignments = ", ".join(f"{name} = ?" for name in updates)
            values = list(updates.values())
            connection.execute(
                f"""UPDATE research_task_dispatches SET status = ?, {assignments},
                    updated_at = ? WHERE session_id = ? AND task_id = ? AND attempt = ?""",
                [target, *values, _now(), session_id, task_id, attempt],
            )
            self._append_event(connection, session_id, task_id, attempt, event_type, {
                "idempotency_key": key, **idempotency_check,
            })
            return self.get_dispatch(session_id, task_id, attempt, connection=connection)

    def record_worker_accepted(
        self, session_id: str, task_id: str, attempt: int, *,
        idempotency_key: str, worker_id: str,
    ) -> dict[str, Any]:
        if not isinstance(worker_id, str) or not worker_id.strip():
            raise ValueError("worker_id is required")
        return self._transition(
            session_id, task_id, attempt, expected="DISPATCH_INTENT",
            target="WORKER_ACCEPTED", event_type="WORKER_ACCEPTED",
            updates={"worker_id": worker_id},
            idempotency_check={"idempotency_key": idempotency_key, "worker_id": worker_id},
        )

    def record_effect_committed(
        self, session_id: str, task_id: str, attempt: int, *,
        idempotency_key: str, effect_digest: str,
    ) -> dict[str, Any]:
        if not isinstance(effect_digest, str) or len(effect_digest) != 64 or any(
            char not in "0123456789abcdef" for char in effect_digest
        ):
            raise ValueError("effect_digest must be a lowercase SHA-256 digest")
        return self._transition(
            session_id, task_id, attempt, expected="WORKER_ACCEPTED",
            target="EFFECT_COMMITTED", event_type="EFFECT_COMMITTED",
            updates={"effect_digest": effect_digest},
            idempotency_check={"idempotency_key": idempotency_key, "effect_digest": effect_digest},
        )

    def record_receipt(
        self, session_id: str, task_id: str, attempt: int, *,
        idempotency_key: str, receipt: dict[str, Any],
    ) -> dict[str, Any]:
        if not isinstance(receipt, dict):
            raise TypeError("receipt must be an object")
        current = self.get_dispatch(session_id, task_id, attempt)
        required = {
            "session_id": session_id, "task_id": task_id,
            "attempt": attempt, "idempotency_key": idempotency_key,
            "payload_digest": current["payload_digest"],
            "worker_id": current["worker_id"],
            "effect_digest": current["effect_digest"], "outcome": "COMMITTED",
        }
        allowed_schemas = {RECEIPT_SCHEMA, "imia.signed-worker-execution-receipt.v1"}
        if receipt.get("schema") not in allowed_schemas or any(
            receipt.get(field) != value for field, value in required.items()
        ):
            raise ResearchExecutionIntegrityError("worker receipt does not match durable dispatch and effect bindings")
        receipt_json = _canonical(receipt)
        receipt_digest = _digest(receipt)
        return self._transition(
            session_id, task_id, attempt, expected="EFFECT_COMMITTED",
            target="RECEIPT_RECORDED", event_type="WORKER_RECEIPT_RECORDED",
            updates={"receipt_json": receipt_json, "receipt_digest": receipt_digest},
            idempotency_check={
                "idempotency_key": idempotency_key, "receipt_digest": receipt_digest,
            },
        )

    def get_dispatch(
        self, session_id: str, task_id: str, attempt: int, *,
        connection: sqlite3.Connection | None = None,
    ) -> dict[str, Any]:
        own = connection is None
        conn = connection or self._connect()
        try:
            row = conn.execute(
                """SELECT idempotency_key, authorized_start_digest, payload_json,
                          payload_digest, status, worker_id, effect_digest,
                          receipt_json, receipt_digest, created_at, updated_at
                   FROM research_task_dispatches
                   WHERE session_id = ? AND task_id = ? AND attempt = ?""",
                (session_id, task_id, attempt),
            ).fetchone()
            if row is None:
                raise KeyError("dispatch intent does not exist")
            keys = (
                "idempotency_key", "authorized_start_digest", "payload_json",
                "payload_digest", "status", "worker_id", "effect_digest",
                "receipt_json", "receipt_digest", "created_at", "updated_at",
            )
            result = dict(zip(keys, row))
            result["payload"] = json.loads(result.pop("payload_json"))
            if result["receipt_json"] is not None:
                result["receipt"] = json.loads(result["receipt_json"])
            result.pop("receipt_json")
            return result
        finally:
            if own:
                conn.close()

    def reconciliation_required(self) -> list[dict[str, Any]]:
        """List ambiguous/incomplete dispatches; never resubmit them automatically."""
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT session_id, task_id, attempt FROM research_task_dispatches
                   WHERE status != 'RECEIPT_RECORDED'
                   ORDER BY created_at, session_id, task_id, attempt"""
            ).fetchall()
        return [self.get_dispatch(*row) for row in rows]

    def verify_dispatch(self, session_id: str, task_id: str, attempt: int) -> dict[str, Any]:
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT sequence, event_json, event_digest
                   FROM research_task_dispatch_events
                   WHERE session_id = ? AND task_id = ? AND attempt = ?
                   ORDER BY sequence""",
                (session_id, task_id, attempt),
            ).fetchall()
        previous = ZERO_DIGEST
        for index, (sequence, event_json, stored_digest) in enumerate(rows):
            try:
                event = json.loads(event_json)
            except (TypeError, ValueError) as exc:
                raise ResearchExecutionIntegrityError("dispatch event JSON is invalid") from exc
            digest = _digest({key: value for key, value in event.items() if key != "event_digest"})
            if (
                sequence != index or event.get("sequence") != index
                or event.get("previous_digest") != previous
                or event.get("event_digest") != digest or stored_digest != digest
            ):
                raise ResearchExecutionIntegrityError("dispatch event chain is invalid")
            previous = digest
        current = self.get_dispatch(session_id, task_id, attempt)
        expected_events = (
            "DISPATCH_INTENT_RECORDED", "WORKER_ACCEPTED",
            "EFFECT_COMMITTED", "WORKER_RECEIPT_RECORDED",
        )[:_STATES.index(current["status"]) + 1]
        observed_events = [json.loads(row[1]).get("event_type") for row in rows]
        if tuple(observed_events) != expected_events:
            raise ResearchExecutionIntegrityError("dispatch state and event history disagree")
        return {
            "valid": True, "status": current["status"],
            "event_count": len(rows), "head_digest": previous,
            "execution_observed": current["status"] in {"EFFECT_COMMITTED", "RECEIPT_RECORDED"},
            "receipt_recorded": current["status"] == "RECEIPT_RECORDED",
            "external_effect_truth_established": False,
            "exactly_once_execution_established": False,
        }

    def record_authenticated_receipt_from_registry(
        self, session_id: str, task_id: str, attempt: int, *,
        idempotency_key: str, receipt: dict[str, Any],
        worker_key_registry: Any,
    ) -> dict[str, Any]:
        """Authenticate and record a receipt using the registry's current active-key snapshot.

        The registry must expose trusted_public_keys(), which validates its
        event history and live projection in one SQLite read transaction.
        Revoked keys are therefore excluded from new receipt validations.
        The registry snapshot is checked before the receipt transition; because
        the registry and dispatch ledger do not share a cross-operation lock,
        this is point-in-time authorization, not an atomic cross-database
        revocation/receipt transaction.
        """
        get_trusted_keys = getattr(worker_key_registry, "trusted_public_keys", None)
        if not callable(get_trusted_keys):
            raise TypeError("worker_key_registry must provide trusted_public_keys()")
        trusted_public_keys = get_trusted_keys()
        if not isinstance(trusted_public_keys, dict):
            raise ResearchExecutionIntegrityError(
                "worker key registry returned an invalid trust snapshot"
            )
        return self.record_authenticated_receipt(
            session_id, task_id, attempt,
            idempotency_key=idempotency_key,
            receipt=receipt,
            trusted_public_keys=trusted_public_keys,
        )

    def record_authenticated_receipt(
        self, session_id: str, task_id: str, attempt: int, *,
        idempotency_key: str, receipt: dict[str, Any],
        trusted_public_keys: dict[str, bytes],
    ) -> dict[str, Any]:
        """Verify an allowlisted Ed25519 worker signature before durable receipt recording.

        Key enrollment/revocation remains caller-governed. A valid signature
        authenticates signed bytes; it does not independently prove execution.
        """
        from imia.research_worker_receipt import (
            WORKER_RECEIPT_SCHEMA,
            validate_signed_worker_receipt,
        )

        current = self.get_dispatch(session_id, task_id, attempt)
        expected = {
            "schema": WORKER_RECEIPT_SCHEMA,
            "session_id": session_id,
            "task_id": task_id,
            "attempt": attempt,
            "idempotency_key": idempotency_key,
            "payload_digest": current["payload_digest"],
            "worker_id": current["worker_id"],
            "effect_digest": current["effect_digest"],
            "outcome": "COMMITTED",
            "worker_key_id": receipt.get("worker_key_id") if isinstance(receipt, dict) else None,
        }
        validate_signed_worker_receipt(
            receipt, trusted_public_keys=trusted_public_keys, expected=expected,
        )
        return self.record_receipt(
            session_id, task_id, attempt,
            idempotency_key=idempotency_key, receipt=receipt,
        )
