"""Durable research event-store integrity and orchestrator integration tests."""

import sqlite3

import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_event_store import (
    ResearchEventIntegrityError,
    ResearchEventStore,
    ResearchEventStoreError,
    event_digest,
)


def make_event(sequence, event_type, payload, previous):
    event = {
        "sequence": sequence,
        "event_type": event_type,
        "payload": payload,
        "previous_digest": previous,
    }
    event["event_digest"] = event_digest(event)
    return event


def test_append_and_reopen_preserves_verified_event_history(tmp_path):
    database = tmp_path / "events.sqlite3"
    store = ResearchEventStore(database)
    first = make_event(0, "SESSION_CREATED", {"seed_questions": ["q1"]}, "0" * 64)
    store.append_event("session-1", first)
    second = make_event(1, "SESSION_STARTED", {"max_cycles": 2}, first["event_digest"])
    store.append_event("session-1", second)

    reopened = ResearchEventStore(database)
    assert reopened.read_events("session-1") == [first, second]
    assert reopened.verify("session-1") == {
        "session_id": "session-1",
        "valid": True,
        "event_count": 2,
        "head_digest": second["event_digest"],
        "sqlite_quick_check": "ok",
        "scientific_truth_established": False,
        "source_authenticity_established": False,
    }


def test_duplicate_sequence_and_wrong_previous_digest_fail_closed(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    first = make_event(0, "CREATED", {}, "0" * 64)
    store.append_event("s", first)
    with pytest.raises(ResearchEventIntegrityError, match="expected sequence"):
        store.append_event("s", first)
    wrong_link = make_event(1, "NEXT", {}, "f" * 64)
    with pytest.raises(ResearchEventIntegrityError, match="hash chain"):
        store.append_event("s", wrong_link)
    assert store.read_events("s") == [first]


def test_event_digest_mismatch_is_rejected_before_write(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    event = make_event(0, "CREATED", {}, "0" * 64)
    event["payload"]["tampered"] = True
    with pytest.raises(ResearchEventIntegrityError, match="digest"):
        store.append_event("s", event)
    assert store.read_events("s") == []


def test_suffix_truncation_is_detected_by_persisted_head(tmp_path):
    database = tmp_path / "events.sqlite3"
    store = ResearchEventStore(database)
    first = make_event(0, "CREATED", {}, "0" * 64)
    second = make_event(1, "NEXT", {}, first["event_digest"])
    store.append_event("s", first)
    store.append_event("s", second)
    with sqlite3.connect(database) as connection:
        connection.execute("DELETE FROM research_events WHERE session_id = ? AND sequence = 1", ("s",))
    with pytest.raises(ResearchEventIntegrityError, match="session head"):
        store.read_events("s")


def test_reordering_or_mutation_is_detected(tmp_path):
    database = tmp_path / "events.sqlite3"
    store = ResearchEventStore(database)
    first = make_event(0, "CREATED", {}, "0" * 64)
    second = make_event(1, "NEXT", {}, first["event_digest"])
    store.append_event("s", first)
    store.append_event("s", second)
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE research_events SET event_json = ? WHERE session_id = ? AND sequence = 0",
            ('{"event_type":"MUTATED"}', "s"),
        )
    with pytest.raises(ResearchEventIntegrityError):
        store.read_events("s")


def test_orchestrator_persists_each_event_before_in_memory_acceptance(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: {"observed": True}},
        event_store=store,
    )
    engine.create_session("durable-session", ["q1"])
    result = engine.run("durable-session", max_cycles=1)

    persisted = store.read_events("durable-session")
    assert persisted == engine.sessions["durable-session"].events
    assert result["audit_valid"] is True
    assert store.verify("durable-session")["event_count"] == result["event_count"]


def test_existing_event_store_schema_version_is_not_silently_downgraded(tmp_path):
    database = tmp_path / "future.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("PRAGMA user_version = 99")
    with pytest.raises(ResearchEventStoreError, match="unsupported event-store schema version"):
        ResearchEventStore(database)
