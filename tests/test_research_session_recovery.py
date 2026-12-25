import sqlite3

import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_event_store import ResearchEventIntegrityError, ResearchEventStore
from imia.research_session_recovery import ResearchSessionRecovery


def test_fresh_process_restore_is_inert_and_resumes_queued_work(tmp_path):
    database = tmp_path / "research.sqlite3"
    event_store = ResearchEventStore(database)
    calls = []
    first = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda context: calls.append(context["question"]) or {"ok": True}},
        event_store=event_store,
        total_budget=12,
    )
    first.create_session("recover-me", ["Q1"])
    first.sessions["recover-me"].queue.append({"question": "Q2", "origin": "FOLLOW_UP"})
    first.sessions["recover-me"].state = "PAUSED"
    checkpoint = ResearchSessionRecovery(event_store).checkpoint(first, "recover-me")

    restored_calls = []
    second = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda context: restored_calls.append(context["question"]) or {}},
        event_store=ResearchEventStore(database),
        total_budget=12,
    )
    recovery = ResearchSessionRecovery(second.event_store)
    restored = recovery.restore(second, "recover-me")

    assert restored["restored"] is True
    assert restored["state"] == "PAUSED"
    assert [item["question"] for item in restored["queued_questions"]] == ["Q1", "Q2"]
    assert restored["adapters_dispatched"] is False
    assert restored["external_effects_replayed"] is False
    assert restored["learning_ledger_restored"] is False
    assert restored["approval_registry_restored"] is False
    assert restored["scheduler_restored"] is False
    assert restored_calls == []
    assert checkpoint["head_digest"] != "0" * 64
    assert second.audit_is_valid("recover-me")
    resumed = second.run("recover-me", max_cycles=1)
    assert resumed["processed_questions"] == ["Q1"]
    assert restored_calls == ["Q1"]


def test_interrupted_running_session_restores_as_paused(tmp_path):
    store = ResearchEventStore(tmp_path / "interrupted.sqlite3")
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("interrupted", ["Q"])
    first.sessions["interrupted"].state = "RUNNING"
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(first, "interrupted")

    second = OpenEndedResearchOrchestrator({}, event_store=ResearchEventStore(store.database))
    result = ResearchSessionRecovery(second.event_store).restore(second, "interrupted")
    assert result["state"] == "PAUSED"
    recovered_event = second.sessions["interrupted"].events[-1]
    assert recovered_event["event_type"] == "SESSION_RECOVERED_INERT"
    assert recovered_event["payload"]["interrupted_state"] == "RUNNING"
    assert recovered_event["payload"]["adapters_dispatched"] is False


def test_stale_checkpoint_fails_closed_when_event_chain_advances(tmp_path):
    store = ResearchEventStore(tmp_path / "stale.sqlite3")
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("stale", ["Q"])
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(first, "stale")
    first._record(first.sessions["stale"], "LATER_EVENT", {"value": 1})

    second = OpenEndedResearchOrchestrator({}, event_store=ResearchEventStore(store.database))
    with pytest.raises(ResearchEventIntegrityError, match="stale"):
        ResearchSessionRecovery(second.event_store).restore(second, "stale")
    assert "stale" not in second.sessions


def test_checkpoint_payload_tampering_is_rejected(tmp_path):
    database = tmp_path / "tampered.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("tampered", ["Q"])
    ResearchSessionRecovery(store).checkpoint(first, "tampered")
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE research_session_checkpoints SET payload_json = ? WHERE session_id = ?",
            ('{"session_id":"tampered"}', "tampered"),
        )

    second = OpenEndedResearchOrchestrator({}, event_store=ResearchEventStore(database))
    with pytest.raises(ResearchEventIntegrityError, match="fields"):
        ResearchSessionRecovery(second.event_store).restore(second, "tampered")
    assert "tampered" not in second.sessions


def test_restore_rejects_missing_checkpoint_and_duplicate_live_session(tmp_path):
    store = ResearchEventStore(tmp_path / "missing.sqlite3")
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    recovery = ResearchSessionRecovery(store)
    with pytest.raises(KeyError, match="no checkpoint"):
        recovery.restore(engine, "missing")
    engine.create_session("live", ["Q"])
    recovery.checkpoint(engine, "live")
    with pytest.raises(ValueError, match="already exists"):
        recovery.restore(engine, "live")


def test_checkpoint_rejects_event_chain_advance_before_commit(tmp_path, monkeypatch):
    from imia.research_scheduler import AdaptiveResearchScheduler

    database = tmp_path / "checkpoint-race.sqlite3"
    store = ResearchEventStore(database)
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    session = engine.create_session("checkpoint-race", ["Q"])
    scheduler = AdaptiveResearchScheduler()
    original_snapshot = scheduler.snapshot

    def advance_event_chain_during_snapshot():
        engine._record(session, "CONCURRENT_EVENT", {"source": "race-test"})
        return original_snapshot()

    monkeypatch.setattr(scheduler, "snapshot", advance_event_chain_during_snapshot)
    recovery = ResearchSessionRecovery(store)
    with pytest.raises(ResearchEventIntegrityError, match="head changed during checkpoint"):
        recovery.checkpoint(
            engine, "checkpoint-race", scheduler=scheduler,
        )

    assert store.read_events("checkpoint-race")[-1]["event_type"] == "CONCURRENT_EVENT"
    with sqlite3.connect(database) as connection:
        checkpoint_count = connection.execute(
            "SELECT COUNT(*) FROM research_session_checkpoints WHERE session_id = ?",
            ("checkpoint-race",),
        ).fetchone()[0]
    assert checkpoint_count == 0
