"""W8.9 scheduler checkpoint/recovery integration tests."""

import sqlite3

import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_event_store import ResearchEventIntegrityError, ResearchEventStore
from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec
from imia.research_session_recovery import ResearchSessionRecovery


def _scheduler_with_interrupted_task():
    scheduler = AdaptiveResearchScheduler(max_parallel_tasks=2, cpu_units=4, memory_mb=4096)
    scheduler.submit_many([
        ResearchTaskSpec(
            task_id="task-1", question_id="question-1", priority=0.8,
            estimated_cost=2.0, cpu_units=1, memory_mb=512, max_attempts=2,
        ),
        ResearchTaskSpec(
            task_id="task-2", question_id="question-2", priority=0.5,
            estimated_cost=1.0, dependencies=("task-1",),
        ),
    ])
    scheduler.schedule(available_budget=10.0)
    scheduler.start("task-1")
    return scheduler


def test_scheduler_checkpoint_restores_interrupted_work_inertly(tmp_path):
    database = tmp_path / "scheduler-recovery.sqlite3"
    store = ResearchEventStore(database)
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    engine.create_session("session-1", ["question-1"])
    scheduler = _scheduler_with_interrupted_task()

    result = ResearchSessionRecovery(store).checkpoint(
        engine, "session-1", scheduler=scheduler,
    )
    assert result["scheduler_checkpointed"] is True

    restored_engine = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    restored = ResearchSessionRecovery(restored_engine.event_store).restore(
        restored_engine, "session-1",
    )
    recovered = restored["scheduler"]

    assert restored["scheduler_restored"] is True
    assert recovered.task_snapshot("task-1")["status"] == "RUNNING"
    assert recovered.task_snapshot("task-1")["recovery_required"] is True
    assert recovered.task_snapshot("task-2")["status"] == "QUEUED"
    assert recovered.reserved_cost == 2.0
    with pytest.raises(ValueError, match="explicit recovery"):
        recovered.start("task-1")

    recovered.recover_interrupted(
        "task-1", actual_cost=0.5, reason="host confirmed worker interruption",
    )
    assert recovered.task_snapshot("task-1")["status"] == "QUEUED"
    assert recovered.task_snapshot("task-1")["recovery_required"] is False


def test_scheduler_checkpoint_tampering_fails_closed(tmp_path):
    database = tmp_path / "scheduler-tampered.sqlite3"
    store = ResearchEventStore(database)
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    engine.create_session("session-2", ["question-1"])
    scheduler = _scheduler_with_interrupted_task()
    ResearchSessionRecovery(store).checkpoint(engine, "session-2", scheduler=scheduler)

    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE research_scheduler_checkpoints SET snapshot_json = ? WHERE session_id = ?",
            ('{"schema":"tampered"}', "session-2"),
        )

    restored_engine = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    with pytest.raises(ResearchEventIntegrityError, match="digest"):
        ResearchSessionRecovery(restored_engine.event_store).restore(
            restored_engine, "session-2",
        )
    assert "session-2" not in restored_engine.sessions


def test_scheduler_snapshot_rejects_incomplete_active_reservation():
    scheduler = _scheduler_with_interrupted_task()
    snapshot = scheduler.snapshot()
    snapshot["tasks"][0]["reservation"] = {"estimated_cost": 2.0}
    with pytest.raises(ValueError, match="incomplete reservation"):
        AdaptiveResearchScheduler.from_snapshot(snapshot)
