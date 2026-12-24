import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec


def task(task_id, **overrides):
    values = dict(
        task_id=task_id, question_id="q1", priority=0.5,
        estimated_cost=1.0, cpu_units=1, memory_mb=256,
        dependencies=(), max_attempts=1,
    )
    values.update(overrides)
    return ResearchTaskSpec(**values)


def test_scheduler_prioritizes_tasks_and_respects_parallel_resource_limits():
    scheduler = AdaptiveResearchScheduler(
        max_parallel_tasks=2, cpu_units=2, memory_mb=512,
    )
    scheduler.submit_many([
        task("low", priority=0.2),
        task("high", priority=0.9),
        task("mid", priority=0.6),
    ])
    result = scheduler.schedule(available_budget=10)
    assert [item["task_id"] for item in result["assigned"]] == ["high", "mid"]
    assert result["active_slots"] == 2
    assert result["reserved_cpu"] == 2
    assert result["reserved_memory_mb"] == 512
    assert result["deferred"] == [{"task_id": "low", "reason": "PARALLEL_SLOT_LIMIT"}]
    assert scheduler.audit_is_valid()


def test_dependencies_are_respected_until_parent_completes():
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([
        task("child", dependencies=("parent",)),
        task("parent"),
    ])
    first = scheduler.schedule(available_budget=10)
    assert [item["task_id"] for item in first["assigned"]] == ["parent"]
    scheduler.start("parent")
    scheduler.complete("parent", actual_cost=0.5)
    second = scheduler.schedule(available_budget=9.5)
    assert [item["task_id"] for item in second["assigned"]] == ["child"]


def test_dependency_failure_blocks_downstream_task():
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([task("parent"), task("child", dependencies=("parent",))])
    scheduler.schedule(available_budget=10)
    scheduler.start("parent")
    scheduler.fail("parent", actual_cost=0.1, error="worker failed", retryable=False)
    result = scheduler.schedule(available_budget=9.9)
    assert scheduler.task_snapshot("child")["status"] == "BLOCKED"
    assert result["assigned"] == []


def test_submission_batch_is_atomic_on_cycle_and_unknown_dependency():
    scheduler = AdaptiveResearchScheduler()
    with pytest.raises(ValueError, match="acyclic"):
        scheduler.submit_many([
            task("a", dependencies=("b",)), task("b", dependencies=("a",)),
        ])
    assert scheduler.snapshot()["tasks"] == []
    with pytest.raises(ValueError, match="unknown dependency"):
        scheduler.submit_many([task("orphan", dependencies=("missing",))])
    assert scheduler.snapshot()["tasks"] == []


def test_budget_and_resource_reservations_prevent_overcommit():
    scheduler = AdaptiveResearchScheduler(
        max_parallel_tasks=3, cpu_units=2, memory_mb=512,
    )
    scheduler.submit_many([
        task("a", priority=0.9, estimated_cost=4, cpu_units=1, memory_mb=256),
        task("b", priority=0.8, estimated_cost=3, cpu_units=1, memory_mb=256),
        task("c", priority=0.7, estimated_cost=1, cpu_units=1, memory_mb=512),
    ])
    result = scheduler.schedule(available_budget=5)
    assert [item["task_id"] for item in result["assigned"]] == ["a"]
    assert result["reserved_cost"] == 4
    assert result["reserved_cpu"] == 1
    assert any(item["reason"] == "BUDGET_RESERVED" for item in result["deferred"])
    assert any(item["reason"] == "RESOURCE_CAPACITY" for item in result["deferred"])


def test_task_that_can_never_fit_budget_is_blocked():
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([task("too-expensive", estimated_cost=20)])
    scheduler.schedule(available_budget=10)
    assert scheduler.task_snapshot("too-expensive")["status"] == "BLOCKED"


def test_actual_cost_reconciles_estimate_and_releases_reservation():
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([task("t", estimated_cost=2)])
    scheduler.schedule(available_budget=10)
    scheduler.start("t")
    result = scheduler.complete("t", actual_cost=1.25)
    assert result["status"] == "COMPLETED"
    assert scheduler.reserved_cost == 0
    assert result["actual_cost"] == pytest.approx(1.25)


def test_estimate_overrun_is_recorded_without_hiding_actual_cost():
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([task("t", estimated_cost=1)])
    scheduler.schedule(available_budget=10)
    scheduler.start("t")
    scheduler.complete("t", actual_cost=1.75)
    event = next(event for event in scheduler.events if event["event_type"] == "TASK_COMPLETED")
    assert event["payload"]["estimate_exceeded"] is True


def test_failure_retry_is_bounded_by_attempt_limit():
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([task("retry", max_attempts=2)])
    scheduler.schedule(available_budget=10)
    scheduler.start("retry")
    first = scheduler.fail("retry", actual_cost=0.2, error="transient")
    assert first["status"] == "QUEUED"
    scheduler.schedule(available_budget=9.8)
    scheduler.start("retry")
    second = scheduler.fail("retry", actual_cost=0.3, error="still failing")
    assert second["status"] == "FAILED"
    assert second["attempts"] == 2


def test_queued_and_scheduled_cancellation_release_resources():
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([task("reserved")])
    scheduler.schedule(available_budget=10)
    assert scheduler.reserved_cost == 1
    result = scheduler.cancel("reserved", reason="superseded")
    assert result["status"] == "CANCELLED"
    assert scheduler.reserved_cost == 0


def test_running_cancellation_holds_reservation_until_worker_confirms_stop():
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([task("running")])
    scheduler.schedule(available_budget=10)
    scheduler.start("running")
    requested = scheduler.cancel("running", reason="operator requested stop")
    assert requested["status"] == "CANCELLATION_REQUESTED"
    assert scheduler.reserved_cost == 1
    final = scheduler.confirm_cancelled("running", actual_cost=0.25)
    assert final["status"] == "CANCELLED"
    assert scheduler.reserved_cost == 0
    assert final["actual_cost"] == pytest.approx(0.25)


def test_interrupted_task_can_be_recovered_and_retried():
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([task("recover", max_attempts=2)])
    scheduler.schedule(available_budget=10)
    scheduler.start("recover")
    recovered = scheduler.recover_interrupted(
        "recover", actual_cost=0.1, reason="worker process lost",
    )
    assert recovered["status"] == "QUEUED"
    scheduler.schedule(available_budget=9.9)
    scheduler.start("recover")
    done = scheduler.complete("recover", actual_cost=0.4)
    assert done["status"] == "COMPLETED"
    assert done["attempts"] == 2
    assert done["actual_cost"] == pytest.approx(0.5)


def test_scheduler_ages_waiting_tasks_and_retains_hash_chain():
    scheduler = AdaptiveResearchScheduler(max_parallel_tasks=1, aging_per_round=0.1)
    scheduler.submit_many([
        task("blocker", priority=0.9), task("waiting", priority=0.1),
    ])
    scheduler.schedule(available_budget=10)
    scheduler.start("blocker")
    for _ in range(4):
        scheduler.schedule(available_budget=10)
    scheduler.complete("blocker", actual_cost=0.1)
    scheduler.schedule(available_budget=9.9)
    event = next(event for event in scheduler.events
                 if event["event_type"] == "TASK_SCHEDULED"
                 and event["payload"]["task_id"] == "waiting")
    assert event["payload"]["effective_priority"] >= 0.5
    assert scheduler.audit_is_valid()


def test_orchestrator_scheduler_shares_budget_with_legacy_execution():
    calls = []
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: calls.append("explored") or {"ok": True}},
        total_budget=5, max_parallel_tasks=1,
    )
    engine.create_session("shared-budget", ["Q"])
    engine.submit_research_tasks(
        "shared-budget", [task("reserved", estimated_cost=4)],
    )
    engine.sessions["shared-budget"].queue[0]["cost_estimates"] = {"EXPLORE": 2}
    result = engine.run("shared-budget", max_cycles=1)
    assert calls == []
    assert any(
        event["event_type"] == "ACTION_BLOCKED"
        and event["payload"]["decision"] == "SESSION_BUDGET_EXCEEDED"
        for event in engine.sessions["shared-budget"].events
    )
    assert result["reserved_cost"] == 4
    assert result["audit_valid"]


def test_orchestrator_settles_actual_cost_into_shared_session_budget():
    engine = OpenEndedResearchOrchestrator({}, total_budget=5)
    engine.create_session("settle", ["Q"])
    engine.submit_research_tasks("settle", [task("settle-task", estimated_cost=2)])
    engine.start_research_task("settle", "settle-task")
    result = engine.complete_research_task("settle", "settle-task", actual_cost=1.25)
    assert result["session"]["spent"] == pytest.approx(1.25)
    assert result["session"]["remaining"] == pytest.approx(3.75)
    assert result["session"]["reserved_cost"] == 0
    assert result["session"]["scheduler"]["audit_valid"]
    assert result["session"]["audit_valid"]


def test_orchestrator_records_cancellation_and_recovery_costs():
    engine = OpenEndedResearchOrchestrator({}, total_budget=5)
    engine.create_session("cancel-recover", ["Q"])
    engine.submit_research_tasks("cancel-recover", [task("cancel-task")])
    engine.start_research_task("cancel-recover", "cancel-task")
    engine.cancel_research_task("cancel-recover", "cancel-task", reason="stop")
    cancelled = engine.confirm_research_task_cancelled(
        "cancel-recover", "cancel-task", actual_cost=0.2,
    )
    assert cancelled["task"]["status"] == "CANCELLED"
    assert cancelled["session"]["spent"] == pytest.approx(0.2)
    assert cancelled["session"]["reserved_cost"] == 0

def test_task_exceeding_hard_resource_capacity_is_blocked():
    scheduler = AdaptiveResearchScheduler(cpu_units=2, memory_mb=512)
    scheduler.submit_many([task("impossible", cpu_units=3)])
    scheduler.schedule(available_budget=10)
    assert scheduler.task_snapshot("impossible")["status"] == "BLOCKED"


def test_invalid_unhashable_task_id_fails_validation_cleanly():
    scheduler = AdaptiveResearchScheduler()
    with pytest.raises(ValueError, match="task_id"):
        scheduler.submit_many([task(["not", "hashable"])])


def test_recovery_rejects_non_boolean_retry_policy():
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([task("recover-invalid")])
    scheduler.schedule(available_budget=10)
    scheduler.start("recover-invalid")
    with pytest.raises(ValueError, match="retryable"):
        scheduler.recover_interrupted(
            "recover-invalid", actual_cost=0, reason="test", retryable="yes",
        )

def test_orchestrator_budget_overrun_is_visible_and_blocks_new_paid_work():
    engine = OpenEndedResearchOrchestrator({}, total_budget=2)
    engine.create_session("overrun", ["Q"])
    engine.submit_research_tasks("overrun", [task("overrun-task", estimated_cost=1)])
    engine.start_research_task("overrun", "overrun-task")
    settled = engine.complete_research_task(
        "overrun", "overrun-task", actual_cost=2.5,
    )
    assert settled["session"]["spent"] == pytest.approx(2.5)
    assert settled["session"]["remaining"] == pytest.approx(-0.5)
    next_plan = engine.submit_research_tasks(
        "overrun", [task("paid-after-overrun", estimated_cost=0.1)],
    )
    assert next_plan["schedule"]["assigned"] == []
    assert next_plan["session"]["scheduler"]["tasks"][-1]["status"] == "BLOCKED"


def test_scheduler_restore_quarantines_in_flight_tasks_and_preserves_reservations():
    scheduler = AdaptiveResearchScheduler(max_parallel_tasks=2, cpu_units=2, memory_mb=512)
    scheduler.submit_many([task("running", max_attempts=2), task("scheduled")])
    scheduler.schedule(available_budget=10)
    scheduler.start("running")
    snapshot = scheduler.snapshot()

    restored = AdaptiveResearchScheduler.from_snapshot(snapshot)

    assert restored.task_snapshot("running")["status"] == "INTERRUPTED"
    assert restored.task_snapshot("scheduled")["status"] == "SCHEDULED"
    assert restored.active_slots == 1
    assert restored.reserved_cost == pytest.approx(1.0)
    recovered = restored.recover_interrupted(
        "running", actual_cost=0.25, reason="process restarted", retryable=True,
    )
    assert recovered["status"] == "QUEUED"
    assert recovered["attempts"] == 1
    assert restored.audit_is_valid()


def test_scheduler_restore_rejects_tampered_snapshot_event_chain():
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([task("tamper")])
    snapshot = scheduler.snapshot()
    snapshot["events"][0]["payload"]["task_id"] = "changed"
    with pytest.raises(ValueError, match="audit"):
        AdaptiveResearchScheduler.from_snapshot(snapshot)


def test_restored_cancellation_requires_confirmation_before_retry():
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([task("cancel-in-flight", max_attempts=2)])
    scheduler.schedule(available_budget=10)
    scheduler.start("cancel-in-flight")
    scheduler.cancel("cancel-in-flight", reason="operator requested stop")

    restored = AdaptiveResearchScheduler.from_snapshot(scheduler.snapshot())
    assert restored.task_snapshot("cancel-in-flight")["status"] == "INTERRUPTED"
    with pytest.raises(ValueError, match="must be confirmed"):
        restored.recover_interrupted(
            "cancel-in-flight", actual_cost=0.1,
            reason="restart recovery", retryable=True,
        )
    cancelled = restored.confirm_cancelled("cancel-in-flight", actual_cost=0.1)
    assert cancelled["status"] == "CANCELLED"
    assert restored.reserved_cost == 0
    assert restored.audit_is_valid()
