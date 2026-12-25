import sqlite3

import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.open_research_policy import OpenResearchPolicy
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


def test_durable_authorized_start_restores_as_interrupted_on_next_process(tmp_path):
    from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec

    database = tmp_path / "volatile-start.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("volatile-start", ["Q"])
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([
        ResearchTaskSpec(
            task_id="volatile-task",
            question_id="Q",
            priority=0.9,
            estimated_cost=1.0,
            max_attempts=3,
        )
    ])
    scheduler.schedule(available_budget=2.0)
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(first, "volatile-start", scheduler=scheduler)

    # First process restores inertly, then the host explicitly reconciles and
    # starts the reserved task. This start is intentionally not checkpointed.
    second = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    second_recovery = ResearchSessionRecovery(second.event_store)
    restored = second_recovery.restore(second, "volatile-start")
    bundle = restored["recovery_bundle"]
    resumed = bundle.authorize_interrupted_task_resume(
        "volatile-task",
        actual_cost=0.0,
        reason="host confirmed prior attempt did not execute",
        available_budget=2.0,
        policy_authorizer=lambda context: True,
        approval_validator=lambda context: True,
    )
    assert resumed["task_reserved"] is True
    started = bundle.authorize_reserved_task_start(
        "volatile-task",
        policy_authorizer=lambda context: True,
        approval_validator=lambda context: True,
    )
    assert started["task"]["status"] == "RUNNING"

    # The authorized start and its audit/checkpoint bindings are durable.
    # Restore retains RUNNING but requires explicit reconciliation; it never
    # silently resumes a worker or replays an external effect.
    third = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    third_recovery = ResearchSessionRecovery(third.event_store)
    restored_again = third_recovery.restore(third, "volatile-start")
    task = restored_again["scheduler"].task_snapshot("volatile-task")
    assert task["status"] == "RUNNING"
    assert task["attempts"] == 1
    assert task["recovery_required"] is True
    assert restored_again["adapters_dispatched"] is False
    assert restored_again["external_effects_replayed"] is False


def _restored_scheduled_task(tmp_path, session_id):
    from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec

    database = tmp_path / f"{session_id}.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session(session_id, ["Q"])
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([
        ResearchTaskSpec(
            task_id="task",
            question_id="Q",
            priority=0.8,
            estimated_cost=1.0,
            max_attempts=2,
        )
    ])
    scheduler.schedule(available_budget=2.0)
    ResearchSessionRecovery(store).checkpoint(
        first, session_id, scheduler=scheduler,
    )
    second = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    restored = ResearchSessionRecovery(second.event_store).restore(second, session_id)
    bundle = restored["recovery_bundle"]
    bundle.authorize_interrupted_task_resume(
        "task",
        actual_cost=0.0,
        reason="host reconciled interrupted attempt",
        available_budget=2.0,
        policy_authorizer=lambda context: True,
        approval_validator=lambda context: True,
    )
    return database, second, bundle


def test_authorized_task_start_commits_scheduler_event_and_checkpoints_atomically(
    tmp_path,
):
    database, orchestrator, bundle = _restored_scheduled_task(tmp_path, "durable-start")
    started = bundle.authorize_reserved_task_start(
        "task",
        policy_authorizer=lambda context: True,
        approval_validator=lambda context: True,
    )
    assert started["task"]["status"] == "RUNNING"
    assert started["task"]["attempts"] == 1
    assert started["adapter_dispatched"] is False
    assert started["external_effect_started"] is False

    events = orchestrator.event_store.read_events("durable-start")
    assert events[-1]["event_type"] == "TASK_START_AUTHORIZED"
    assert events[-1]["payload"]["task_id"] == "task"
    assert events[-1]["payload"]["adapter_dispatched"] is False

    third = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    restored = ResearchSessionRecovery(third.event_store).restore(
        third, "durable-start",
    )
    task = restored["scheduler"].task_snapshot("task")
    assert task["status"] == "RUNNING"
    assert task["attempts"] == 1
    assert task["recovery_required"] is True
    assert restored["adapters_dispatched"] is False
    assert restored["external_effects_replayed"] is False


def test_authorized_task_start_database_failure_leaves_live_and_durable_state_unchanged(
    tmp_path,
):
    database, orchestrator, bundle = _restored_scheduled_task(
        tmp_path, "failed-durable-start",
    )
    before_events = orchestrator.event_store.read_events("failed-durable-start")
    before_scheduler = bundle.scheduler.snapshot()
    with sqlite3.connect(database) as connection:
        connection.execute(
            """CREATE TRIGGER reject_task_start BEFORE INSERT ON research_events
               WHEN NEW.event_json LIKE '%TASK_START_AUTHORIZED%'
               BEGIN SELECT RAISE(ABORT, 'injected task-start failure'); END"""
        )

    with pytest.raises(sqlite3.IntegrityError, match="injected task-start failure"):
        bundle.authorize_reserved_task_start(
            "task",
            policy_authorizer=lambda context: True,
            approval_validator=lambda context: True,
        )

    assert bundle.scheduler.snapshot() == before_scheduler
    assert orchestrator.event_store.read_events("failed-durable-start") == before_events
    assert bundle.scheduler.task_snapshot("task")["status"] == "SCHEDULED"
    with sqlite3.connect(database) as connection:
        row = connection.execute(
            """SELECT event_count, head_digest FROM research_scheduler_checkpoints
               WHERE session_id = ?""",
            ("failed-durable-start",),
        ).fetchone()
    assert row == (len(before_events), before_events[-1]["event_digest"])



@pytest.mark.parametrize(
    "runtime_kwargs",
    [
        {"total_budget": 99.0},
        {"max_questions": 7},
        {
            "policy": OpenResearchPolicy(
                max_estimated_cost=100.0,
                require_approval_for_external_effects=False,
            )
        },
    ],
)
def test_restore_rejects_runtime_orchestrator_configuration_drift(
    tmp_path, runtime_kwargs,
):
    database = tmp_path / "orchestrator-config.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator(
        {}, event_store=store, total_budget=100.0, max_questions=25,
    )
    first.create_session("config-bound", ["Q"])
    ResearchSessionRecovery(store).checkpoint(first, "config-bound")

    runtime = {
        "total_budget": 100.0,
        "max_questions": 25,
    }
    runtime.update(runtime_kwargs)
    second = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database), **runtime,
    )
    with pytest.raises(
        ResearchEventIntegrityError,
        match="runtime orchestrator budget, limits, or policy differ",
    ):
        ResearchSessionRecovery(second.event_store).restore(second, "config-bound")
    assert "config-bound" not in second.sessions


def test_checkpoint_records_orchestrator_configuration(tmp_path):
    store = ResearchEventStore(tmp_path / "orchestrator-config-recorded.sqlite3")
    engine = OpenEndedResearchOrchestrator(
        {}, event_store=store, total_budget=17.5, max_questions=9,
        policy=OpenResearchPolicy(
            max_estimated_cost=12.0,
            require_approval_for_external_effects=True,
            require_approval_for_sensitive_actions=False,
        ),
    )
    engine.create_session("config-recorded", ["Q"])
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(engine, "config-recorded")
    with sqlite3.connect(store.database) as connection:
        raw = connection.execute(
            "SELECT payload_json FROM research_session_checkpoints WHERE session_id=?",
            ("config-recorded",),
        ).fetchone()[0]
    payload = __import__("json").loads(raw)
    assert payload["orchestrator_config"] == {
        "total_budget": 17.5,
        "max_questions": 9,
        "policy": engine.policy.to_dict(),
    }
