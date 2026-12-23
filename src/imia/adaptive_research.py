"""Deterministic adaptive research-queue orchestration.

This module schedules investigations and preserves negative/failed outcomes.
It creates candidate follow-up work without promoting findings or asserting truth.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import math
from typing import Any

SCHEMA = "imia.adaptive-research-plan.v1"
TASK_STATES = frozenset({"QUEUED", "RUNNING", "COMPLETED", "FAILED", "BLOCKED"})


@dataclass(frozen=True)
class ResearchTask:
    task_id: str
    question: str
    task_type: str = "INVESTIGATION"
    priority: int = 0
    estimated_cost: float = 1.0
    parent_task_id: str | None = None
    evidence_state: str = "UNVERIFIED"
    status: str = "QUEUED"
    sequence: int = 0
    outcome_note: str = ""

    def validate(self) -> list[str]:
        errors = []
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            errors.append("task_id must be non-empty")
        if not isinstance(self.question, str) or not self.question.strip():
            errors.append("question must be non-empty")
        if not isinstance(self.task_type, str) or not self.task_type.strip():
            errors.append("task_type must be non-empty")
        if isinstance(self.priority, bool) or not isinstance(self.priority, int):
            errors.append("priority must be an integer")
        if (isinstance(self.estimated_cost, bool)
                or not isinstance(self.estimated_cost, (int, float))
                or not math.isfinite(self.estimated_cost)
                or self.estimated_cost < 0):
            errors.append("estimated_cost must be finite and non-negative")
        if self.status not in TASK_STATES:
            errors.append("unknown task status")
        if not isinstance(self.evidence_state, str) or not self.evidence_state.strip():
            errors.append("evidence_state must be non-empty")
        return errors


@dataclass(frozen=True)
class ResearchPlan:
    tasks: tuple[ResearchTask, ...] = ()
    budget: float = 100.0
    spent: float = 0.0
    reserved: float = 0.0
    next_sequence: int = 1
    schema: str = SCHEMA

    def validate(self) -> list[str]:
        errors = []
        if self.schema != SCHEMA:
            errors.append("unsupported research-plan schema")
        for name, value in (("budget", self.budget), ("spent", self.spent), ("reserved", self.reserved)):
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(value) or value < 0):
                errors.append(f"{name} must be finite and non-negative")
        if isinstance(self.next_sequence, bool) or not isinstance(self.next_sequence, int) or self.next_sequence < 1:
            errors.append("next_sequence must be a positive integer")
        ids = [task.task_id for task in self.tasks]
        if len(ids) != len(set(ids)):
            errors.append("task IDs must be unique")
        known = set(ids)
        for task in self.tasks:
            errors.extend(f"{task.task_id}: {error}" for error in task.validate())
            if task.parent_task_id is not None and task.parent_task_id not in known:
                errors.append(f"{task.task_id}: unknown parent task")
        if self.spent + self.reserved > self.budget:
            errors.append("spent plus reserved cost exceeds plan budget")
        return errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "budget": self.budget,
            "spent": self.spent,
            "reserved": self.reserved,
            "next_sequence": self.next_sequence,
            "tasks": [asdict(task) for task in self.tasks],
        }


def add_research_task(plan: ResearchPlan, task: ResearchTask) -> ResearchPlan:
    errors = plan.validate() + task.validate()
    if errors:
        raise ValueError("; ".join(errors))
    if any(existing.task_id == task.task_id for existing in plan.tasks):
        raise ValueError(f"duplicate task ID: {task.task_id}")
    if task.parent_task_id is not None and not any(
        existing.task_id == task.parent_task_id for existing in plan.tasks
    ):
        raise ValueError(f"unknown parent task: {task.parent_task_id}")
    normalized = replace(task, sequence=plan.next_sequence, status="QUEUED")
    revised = replace(
        plan, tasks=plan.tasks + (normalized,), next_sequence=plan.next_sequence + 1
    )
    if revised.validate():
        raise ValueError("; ".join(revised.validate()))
    return revised


def select_next_task(plan: ResearchPlan) -> dict[str, Any]:
    """Select the highest-priority affordable queued task deterministically."""
    errors = plan.validate()
    if errors:
        return {"selected": None, "decision": "INVALID_PLAN", "errors": errors}
    candidates = sorted(
        (task for task in plan.tasks if task.status == "QUEUED"),
        key=lambda task: (-task.priority, task.sequence, task.task_id),
    )
    for task in candidates:
        if plan.spent + plan.reserved + task.estimated_cost <= plan.budget:
            revised_tasks = tuple(
                replace(item, status="RUNNING") if item.task_id == task.task_id else item
                for item in plan.tasks
            )
            return {
                "selected": asdict(replace(task, status="RUNNING")),
                "decision": "SELECTED",
                "plan": replace(
                    plan, tasks=revised_tasks,
                    reserved=plan.reserved + task.estimated_cost,
                ).to_dict(),
            }
    if candidates:
        return {
            "selected": None, "decision": "BUDGET_EXHAUSTED",
            "errors": ["no queued task fits the remaining budget"],
        }
    return {"selected": None, "decision": "NO_QUEUED_TASKS", "errors": []}


def record_task_outcome(
    plan: ResearchPlan,
    task_id: str,
    *,
    outcome: str,
    actual_cost: float,
    follow_up_tasks: tuple[ResearchTask, ...] = (),
    outcome_note: str = "",
) -> ResearchPlan:
    """Record success or failure and enqueue explicitly proposed follow-up work.

    Follow-ups are permitted for negative, failed, uncertain or contradictory
    outcomes. Their evidence state is retained; no task outcome is promoted.
    """
    errors = plan.validate()
    if errors:
        raise ValueError("; ".join(errors))
    if outcome not in {"COMPLETED", "FAILED"}:
        raise ValueError("outcome must be COMPLETED or FAILED")
    if (isinstance(actual_cost, bool) or not isinstance(actual_cost, (int, float))
            or not math.isfinite(actual_cost) or actual_cost < 0):
        raise ValueError("actual_cost must be finite and non-negative")
    matches = [task for task in plan.tasks if task.task_id == task_id]
    if len(matches) != 1:
        raise KeyError(f"unknown task: {task_id}")
    if matches[0].status != "RUNNING":
        raise ValueError("only a RUNNING task can receive an outcome")

    running_task = matches[0]
    revised_reserved = plan.reserved - running_task.estimated_cost
    if revised_reserved < 0:
        raise ValueError("running task reservation is inconsistent")
    if plan.spent + actual_cost + revised_reserved > plan.budget:
        raise ValueError("actual cost would exceed the research budget")
    revised_tasks = tuple(
        replace(task, status=outcome, outcome_note=outcome_note)
        if task.task_id == task_id else task
        for task in plan.tasks
    )
    revised = replace(
        plan, tasks=revised_tasks, spent=plan.spent + actual_cost,
        reserved=revised_reserved,
    )
    for follow_up in follow_up_tasks:
        if follow_up.parent_task_id not in (None, task_id):
            raise ValueError("follow-up parent must be the completed task")
        child = replace(follow_up, parent_task_id=task_id)
        revised = add_research_task(revised, child)
    return revised


def derive_follow_up_tasks(
    task_id: str,
    suggestions: tuple[dict[str, Any], ...],
) -> tuple[ResearchTask, ...]:
    """Convert explicit research suggestions into queued tasks, not findings."""
    tasks = []
    for index, suggestion in enumerate(suggestions, start=1):
        if not isinstance(suggestion, dict):
            raise ValueError("each suggestion must be an object")
        tasks.append(ResearchTask(
            task_id=str(suggestion.get("task_id") or f"{task_id}-followup-{index}"),
            question=str(suggestion.get("question", "")),
            task_type=str(suggestion.get("task_type", "FOLLOW_UP")),
            priority=suggestion.get("priority", 0),
            estimated_cost=suggestion.get("estimated_cost", 1.0),
            parent_task_id=task_id,
            evidence_state=str(suggestion.get("evidence_state", "UNVERIFIED")),
        ))
    return tuple(tasks)
