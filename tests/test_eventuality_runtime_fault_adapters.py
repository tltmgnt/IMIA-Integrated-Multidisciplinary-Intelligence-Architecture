"""Runtime fault-injection tests for the isolated ResearchEventStore.

These tests exercise the real SQLite-backed component in temporary databases.
They do not simulate power loss, filesystem corruption, or production deployment.
"""
from __future__ import annotations

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from imia.research_event_store import (
    ZERO_DIGEST,
    ResearchEventIntegrityError,
    ResearchEventStore,
    event_digest,
)


def make_event(sequence: int, event_type: str, payload: dict, previous: str) -> dict:
    event = {
        "sequence": sequence,
        "event_type": event_type,
        "payload": payload,
        "previous_digest": previous,
    }
    event["event_digest"] = event_digest(event)
    return event


def test_fi007_duplicate_replay_is_rejected_without_mutating_history(tmp_path):
    store = ResearchEventStore(tmp_path / "replay.sqlite3")
    first = make_event(0, "RESEARCH_STARTED", {"run_id": "r-1"}, ZERO_DIGEST)
    store.append_event("session", first)

    with pytest.raises(ResearchEventIntegrityError, match="expected sequence"):
        store.append_event("session", first)

    assert store.read_events("session") == [first]
    assert store.verify("session")["event_count"] == 1


def test_fi008_concurrent_conflicting_writers_cannot_both_commit(tmp_path):
    store = ResearchEventStore(tmp_path / "concurrent.sqlite3")
    barrier = Barrier(2)

    def writer(value: str) -> str:
        event = make_event(0, "WORKER_RESULT", {"worker": value}, ZERO_DIGEST)
        barrier.wait(timeout=5)
        try:
            store.append_event("shared-session", event)
            return "COMMITTED"
        except ResearchEventIntegrityError:
            return "CONFLICT_REJECTED"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(writer, ("worker-a", "worker-b")))

    assert outcomes.count("COMMITTED") == 1
    assert outcomes.count("CONFLICT_REJECTED") == 1
    persisted = store.read_events("shared-session")
    assert len(persisted) == 1
    assert persisted[0]["payload"]["worker"] in {"worker-a", "worker-b"}


def test_fi009_interrupted_batch_write_rolls_back_all_rows(tmp_path):
    database = tmp_path / "interrupted.sqlite3"
    store = ResearchEventStore(database)
    first = make_event(0, "FIRST", {"value": 1}, ZERO_DIGEST)
    second = make_event(1, "SECOND", {"value": 2}, first["event_digest"])

    # Abort the second INSERT inside SQLite's transaction. This deterministically
    # exercises rollback after the first INSERT; it is not a power-loss simulation.
    with sqlite3.connect(database) as connection:
        connection.execute(
            """
            CREATE TRIGGER inject_second_insert_abort
            BEFORE INSERT ON research_events
            WHEN NEW.sequence = 1
            BEGIN
                SELECT RAISE(ABORT, 'injected persistence interruption');
            END;
            """
        )

    with pytest.raises(sqlite3.IntegrityError, match="injected persistence interruption"):
        store.append_events("atomic-session", [first, second])

    assert store.read_events("atomic-session") == []
    assert store.reconcile_session("atomic-session")["status"] == "EMPTY"


def test_fi010_corrupted_storage_is_detected_and_quarantined_read_only(tmp_path):
    database = tmp_path / "corrupt.sqlite3"
    store = ResearchEventStore(database)
    first = make_event(0, "CREATED", {"value": "original"}, ZERO_DIGEST)
    store.append_event("session", first)

    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE research_events SET event_json = ? WHERE session_id = ? AND sequence = 0",
            ('{"truncated":', "session"),
        )

    report = store.reconcile_session("session")
    assert report["status"] == "INCONSISTENT"
    assert "INVALID_EVENT_JSON" in report["issues"]
    assert report["recovery_action"] == "QUARANTINE_READ_ONLY"
    assert report["storage_mutated"] is False
    with pytest.raises(ResearchEventIntegrityError, match="stored event JSON is invalid"):
        store.read_events("session")
