import hashlib
import sqlite3

import pytest

from imia.research_event_store import ResearchEventStore, canonical_json, event_digest
from imia.research_execution_ledger import (
    RECEIPT_SCHEMA, ResearchExecutionIntegrityError, ResearchExecutionLedger,
    worker_idempotency_key,
)


def _authorized_start(database):
    store = ResearchEventStore(database)
    event = {
        "sequence": 0, "event_type": "TASK_START_AUTHORIZED",
        "payload": {
            "task_id": "task-1", "attempt": 1,
            "adapter_dispatched": False, "external_effect_started": False,
        },
        "previous_digest": "0" * 64,
    }
    event["event_digest"] = event_digest(event)
    store.append_event("session-1", event)
    return store


def _receipt(ledger, key):
    dispatch = ledger.get_dispatch("session-1", "task-1", 1)
    return {
        "schema": RECEIPT_SCHEMA,
        "session_id": "session-1", "task_id": "task-1", "attempt": 1,
        "idempotency_key": key,
        "payload_digest": dispatch["payload_digest"],
        "worker_id": "worker-a", "effect_digest": "a" * 64,
        "outcome": "COMMITTED",
    }


def test_dispatch_requires_durable_authorized_start_and_is_idempotent(tmp_path):
    database = tmp_path / "execution.sqlite3"
    ResearchEventStore(database)
    ledger = ResearchExecutionLedger(database)
    with pytest.raises(ResearchExecutionIntegrityError, match="TASK_START_AUTHORIZED"):
        ledger.prepare_dispatch("session-1", "task-1", 1, {"operation": "calculate"})

    _authorized_start(database)
    first = ledger.prepare_dispatch("session-1", "task-1", 1, {"operation": "calculate"})
    second = ledger.prepare_dispatch("session-1", "task-1", 1, {"operation": "calculate"})
    assert first == second
    assert first["status"] == "DISPATCH_INTENT"
    assert first["idempotency_key"] == worker_idempotency_key("session-1", "task-1", 1)
    assert ledger.verify_dispatch("session-1", "task-1", 1)["event_count"] == 1


def test_dispatch_rejects_payload_conflict_for_same_attempt(tmp_path):
    database = tmp_path / "conflict.sqlite3"
    _authorized_start(database)
    ledger = ResearchExecutionLedger(database)
    ledger.prepare_dispatch("session-1", "task-1", 1, {"operation": "calculate"})
    with pytest.raises(ResearchExecutionIntegrityError, match="conflicts"):
        ledger.prepare_dispatch("session-1", "task-1", 1, {"operation": "delete"})


def test_worker_acceptance_effect_and_receipt_are_ordered_and_restart_safe(tmp_path):
    database = tmp_path / "progress.sqlite3"
    _authorized_start(database)
    ledger = ResearchExecutionLedger(database)
    intent = ledger.prepare_dispatch("session-1", "task-1", 1, {"operation": "calculate"})
    key = intent["idempotency_key"]
    accepted = ledger.record_worker_accepted(
        "session-1", "task-1", 1, idempotency_key=key, worker_id="worker-a",
    )
    assert accepted["status"] == "WORKER_ACCEPTED"
    effect = ledger.record_effect_committed(
        "session-1", "task-1", 1, idempotency_key=key, effect_digest="a" * 64,
    )
    assert effect["status"] == "EFFECT_COMMITTED"

    restarted = ResearchExecutionLedger(database)
    assert restarted.reconciliation_required()[0]["status"] == "EFFECT_COMMITTED"
    receipt = _receipt(restarted, key)
    completed = restarted.record_receipt(
        "session-1", "task-1", 1, idempotency_key=key, receipt=receipt,
    )
    assert completed["status"] == "RECEIPT_RECORDED"
    assert completed["receipt_digest"] == hashlib.sha256(
        canonical_json(receipt).encode()
    ).hexdigest()
    assert restarted.reconciliation_required() == []
    assert restarted.verify_dispatch("session-1", "task-1", 1)["receipt_recorded"] is True


def test_transition_replay_is_idempotent_but_conflicting_worker_is_rejected(tmp_path):
    database = tmp_path / "replay.sqlite3"
    _authorized_start(database)
    ledger = ResearchExecutionLedger(database)
    intent = ledger.prepare_dispatch("session-1", "task-1", 1, {"operation": "calculate"})
    key = intent["idempotency_key"]
    first = ledger.record_worker_accepted(
        "session-1", "task-1", 1, idempotency_key=key, worker_id="worker-a",
    )
    second = ledger.record_worker_accepted(
        "session-1", "task-1", 1, idempotency_key=key, worker_id="worker-a",
    )
    assert first == second
    with pytest.raises(ResearchExecutionIntegrityError, match="conflicting replay"):
        ledger.record_worker_accepted(
            "session-1", "task-1", 1, idempotency_key=key, worker_id="worker-b",
        )


def test_receipt_must_match_worker_and_effect_bindings(tmp_path):
    database = tmp_path / "receipt.sqlite3"
    _authorized_start(database)
    ledger = ResearchExecutionLedger(database)
    intent = ledger.prepare_dispatch("session-1", "task-1", 1, {"operation": "calculate"})
    key = intent["idempotency_key"]
    ledger.record_worker_accepted(
        "session-1", "task-1", 1, idempotency_key=key, worker_id="worker-a",
    )
    ledger.record_effect_committed(
        "session-1", "task-1", 1, idempotency_key=key, effect_digest="a" * 64,
    )
    receipt = _receipt(ledger, key)
    receipt["worker_id"] = "worker-b"
    with pytest.raises(ResearchExecutionIntegrityError, match="does not match"):
        ledger.record_receipt(
            "session-1", "task-1", 1, idempotency_key=key, receipt=receipt,
        )


def test_dispatch_state_and_event_chain_tampering_are_detected(tmp_path):
    database = tmp_path / "tamper.sqlite3"
    _authorized_start(database)
    ledger = ResearchExecutionLedger(database)
    ledger.prepare_dispatch("session-1", "task-1", 1, {"operation": "calculate"})
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE research_task_dispatch_events SET event_digest = ?",
            ("f" * 64,),
        )
    with pytest.raises(ResearchExecutionIntegrityError, match="chain is invalid"):
        ledger.verify_dispatch("session-1", "task-1", 1)

def test_earlier_transition_replay_after_progress_returns_current_state(tmp_path):
    database = tmp_path / "advanced-replay.sqlite3"
    _authorized_start(database)
    ledger = ResearchExecutionLedger(database)
    intent = ledger.prepare_dispatch("session-1", "task-1", 1, {"operation": "calculate"})
    key = intent["idempotency_key"]
    ledger.record_worker_accepted(
        "session-1", "task-1", 1, idempotency_key=key, worker_id="worker-a",
    )
    ledger.record_effect_committed(
        "session-1", "task-1", 1, idempotency_key=key, effect_digest="a" * 64,
    )
    receipt = _receipt(ledger, key)
    final = ledger.record_receipt(
        "session-1", "task-1", 1, idempotency_key=key, receipt=receipt,
    )
    assert ledger.record_worker_accepted(
        "session-1", "task-1", 1, idempotency_key=key, worker_id="worker-a",
    ) == final
    assert ledger.record_effect_committed(
        "session-1", "task-1", 1, idempotency_key=key, effect_digest="a" * 64,
    ) == final
    assert ledger.record_receipt(
        "session-1", "task-1", 1, idempotency_key=key, receipt=receipt,
    ) == final
