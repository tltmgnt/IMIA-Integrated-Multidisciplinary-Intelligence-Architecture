import pytest

from imia.adaptive_research import (
    ResearchPlan,
    ResearchTask,
    add_research_task,
    derive_follow_up_tasks,
    record_task_outcome,
    select_next_task,
)


def test_priority_selection_is_deterministic():
    plan = ResearchPlan(budget=10)
    plan = add_research_task(plan, ResearchTask("low", "Low priority", priority=1))
    plan = add_research_task(plan, ResearchTask("high", "High priority", priority=5))
    result = select_next_task(plan)
    assert result["decision"] == "SELECTED"
    assert result["selected"]["task_id"] == "high"
    assert next(t for t in result["plan"]["tasks"] if t["task_id"] == "high")["status"] == "RUNNING"


def test_budget_skips_unaffordable_task_and_selects_affordable_task():
    plan = ResearchPlan(budget=4, spent=1)
    plan = add_research_task(plan, ResearchTask("expensive", "Large", priority=10, estimated_cost=5))
    plan = add_research_task(plan, ResearchTask("small", "Small", priority=1, estimated_cost=2))
    result = select_next_task(plan)
    assert result["selected"]["task_id"] == "small"


def test_failed_or_negative_outcome_can_generate_follow_up():
    plan = add_research_task(
        ResearchPlan(budget=10),
        ResearchTask("root", "Test a conjecture", estimated_cost=2, evidence_state="HYPOTHESIZED"),
    )
    selected = select_next_task(plan)
    running = ResearchPlan(
        tasks=tuple(
            ResearchTask(**task) for task in selected["plan"]["tasks"]
        ),
        budget=10,
        next_sequence=selected["plan"]["next_sequence"],
    )
    followups = derive_follow_up_tasks("root", ({
        "question": "Investigate why the conjecture failed",
        "priority": 8,
        "evidence_state": "CONTRADICTED_BY_EVIDENCE",
    },))
    revised = record_task_outcome(
        running, "root", outcome="FAILED", actual_cost=1, follow_up_tasks=followups
    )
    assert next(t for t in revised.tasks if t.task_id == "root").status == "FAILED"
    child = next(t for t in revised.tasks if t.task_id == "root-followup-1")
    assert child.status == "QUEUED"
    assert child.evidence_state == "CONTRADICTED_BY_EVIDENCE"
    assert child.parent_task_id == "root"


def test_duplicate_and_unknown_parent_are_rejected():
    plan = add_research_task(ResearchPlan(), ResearchTask("a", "Question"))
    with pytest.raises(ValueError, match="duplicate"):
        add_research_task(plan, ResearchTask("a", "Duplicate"))
    with pytest.raises(ValueError, match="unknown parent"):
        add_research_task(plan, ResearchTask("b", "Child", parent_task_id="missing"))


def test_outcome_requires_running_task_and_respects_actual_budget():
    plan = add_research_task(
        ResearchPlan(budget=2), ResearchTask("a", "Question", estimated_cost=1)
    )
    with pytest.raises(ValueError, match="RUNNING"):
        record_task_outcome(plan, "a", outcome="COMPLETED", actual_cost=1)
    selected = select_next_task(plan)
    running = ResearchPlan(
        tasks=tuple(ResearchTask(**task) for task in selected["plan"]["tasks"]),
        budget=2,
        next_sequence=selected["plan"]["next_sequence"],
    )
    with pytest.raises(ValueError, match="budget"):
        record_task_outcome(running, "a", outcome="COMPLETED", actual_cost=3)


def test_no_tasks_and_budget_exhaustion_are_explicit():
    assert select_next_task(ResearchPlan())["decision"] == "NO_QUEUED_TASKS"
    plan = add_research_task(
        ResearchPlan(budget=1), ResearchTask("a", "Question", estimated_cost=2)
    )
    assert select_next_task(plan)["decision"] == "BUDGET_EXHAUSTED"
