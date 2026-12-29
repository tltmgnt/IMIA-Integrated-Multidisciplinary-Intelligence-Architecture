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



def test_append_events_commits_batch_atomically(tmp_path):
    store = ResearchEventStore(tmp_path / "atomic-batch.sqlite3")
    first = {
        "sequence": 0,
        "event_type": "FIRST",
        "payload": {"value": 1},
        "previous_digest": "0" * 64,
    }
    first["event_digest"] = event_digest(first)
    invalid_second = {
        "sequence": 2,
        "event_type": "SECOND",
        "payload": {"value": 2},
        "previous_digest": first["event_digest"],
    }
    invalid_second["event_digest"] = event_digest(invalid_second)

    with pytest.raises(ResearchEventIntegrityError, match="expected sequence 1"):
        store.append_events("atomic", [first, invalid_second])

    assert store.read_events("atomic") == []
    assert store.reconcile_session("atomic")["status"] == "EMPTY"

    second = {
        "sequence": 1,
        "event_type": "SECOND",
        "payload": {"value": 2},
        "previous_digest": first["event_digest"],
    }
    second["event_digest"] = event_digest(second)
    store.append_events("atomic", [first, second])
    events = store.read_events("atomic")
    assert [item["event_type"] for item in events] == ["FIRST", "SECOND"]
    assert store.verify("atomic")["event_count"] == 2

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


def test_reconcile_reports_clean_chain_without_mutation(tmp_path):
    database = tmp_path / "events.sqlite3"
    store = ResearchEventStore(database)
    first = make_event(0, "CREATED", {"value": 1}, "0" * 64)
    second = make_event(1, "NEXT", {"value": 2}, first["event_digest"])
    store.append_event("s", first)
    store.append_event("s", second)

    before = store.read_events("s")
    report = store.reconcile_session("s")
    assert report["status"] == "CLEAN"
    assert report["event_rows"] == report["declared_event_count"] == 2
    assert report["verified_prefix_count"] == 2
    assert report["computed_head_digest"] == second["event_digest"]
    assert report["storage_mutated"] is False
    assert store.read_events("s") == before


def test_reconcile_detects_missing_suffix_and_preserves_head(tmp_path):
    database = tmp_path / "events.sqlite3"
    store = ResearchEventStore(database)
    first = make_event(0, "CREATED", {}, "0" * 64)
    second = make_event(1, "NEXT", {}, first["event_digest"])
    store.append_event("s", first)
    store.append_event("s", second)
    with sqlite3.connect(database) as connection:
        connection.execute(
            "DELETE FROM research_events WHERE session_id = ? AND sequence = 1", ("s",)
        )

    report = store.reconcile_session("s")
    assert report["status"] == "INCONSISTENT"
    assert "EVENT_COUNT_HEAD_MISMATCH" in report["issues"]
    assert "HEAD_DIGEST_MISMATCH" in report["issues"]
    assert report["recovery_action"] == "QUARANTINE_READ_ONLY"
    assert report["storage_mutated"] is False
    with sqlite3.connect(database) as connection:
        count, digest = connection.execute(
            "SELECT event_count, head_digest FROM session_heads WHERE session_id = ?", ("s",)
        ).fetchone()
    assert count == 2
    assert digest == second["event_digest"]


def test_reconcile_detects_invalid_json_without_rewriting_row(tmp_path):
    database = tmp_path / "events.sqlite3"
    store = ResearchEventStore(database)
    first = make_event(0, "CREATED", {}, "0" * 64)
    store.append_event("s", first)
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE research_events SET event_json = ? WHERE session_id = ? AND sequence = 0",
            ("{broken", "s"),
        )

    report = store.reconcile_session("s")
    assert report["status"] == "INCONSISTENT"
    assert "INVALID_EVENT_JSON" in report["issues"]
    assert report["verified_prefix_count"] == 0
    with sqlite3.connect(database) as connection:
        stored = connection.execute(
            "SELECT event_json FROM research_events WHERE session_id = ? AND sequence = 0",
            ("s",),
        ).fetchone()[0]
    assert stored == "{broken"


def test_reconcile_detects_event_digest_mutation(tmp_path):
    database = tmp_path / "events.sqlite3"
    store = ResearchEventStore(database)
    first = make_event(0, "CREATED", {}, "0" * 64)
    store.append_event("s", first)
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE research_events SET event_json = ? WHERE session_id = ? AND sequence = 0",
            ('{"event_type":"ALTERED","event_digest":"' + first["event_digest"] +
             '","payload":{},"previous_digest":"' + "0" * 64 + '","sequence":0}', "s"),
        )

    report = store.reconcile_session("s")
    assert report["status"] == "INCONSISTENT"
    assert "EVENT_DIGEST_MISMATCH" in report["issues"]


def test_reconcile_distinguishes_empty_session_from_missing_head_with_rows(tmp_path):
    database = tmp_path / "events.sqlite3"
    store = ResearchEventStore(database)
    assert store.reconcile_session("empty")["status"] == "EMPTY"
    first = make_event(0, "CREATED", {}, "0" * 64)
    store.append_event("s", first)
    with sqlite3.connect(database) as connection:
        connection.execute("PRAGMA foreign_keys = OFF")
        connection.execute("DELETE FROM session_heads WHERE session_id = ?", ("s",))
    report = store.reconcile_session("s")
    assert report["status"] == "INCONSISTENT"
    assert "MISSING_SESSION_HEAD" in report["issues"]
    assert report["recovery_action"] == "QUARANTINE_READ_ONLY"

@pytest.mark.parametrize("reader_name", ["read_events", "reconcile_session"])
def test_session_read_uses_one_snapshot_during_concurrent_append(
    tmp_path, monkeypatch, reader_name,
):
    from contextlib import contextmanager

    store = ResearchEventStore(tmp_path / f"{reader_name}.sqlite3")
    event = make_event(0, "CONCURRENT_APPEND", {"value": 1}, "0" * 64)
    original_connection = store._connection
    interleaved = False

    @contextmanager
    def interleaving_connection():
        nonlocal interleaved
        with original_connection() as connection:
            class ConnectionProxy:
                def execute(self, statement, parameters=()):
                    nonlocal interleaved
                    cursor = connection.execute(statement, parameters)
                    if (
                        not interleaved
                        and statement.startswith(
                            "SELECT event_count, head_digest FROM session_heads"
                        )
                    ):
                        interleaved = True
                        store.append_event("s", event)
                    return cursor

            yield ConnectionProxy()

    monkeypatch.setattr(store, "_connection", interleaving_connection)
    result = getattr(store, reader_name)("s")

    assert interleaved is True
    if reader_name == "read_events":
        assert result == []
    else:
        assert result["status"] == "EMPTY"
    assert store.read_events("s") == [event]
