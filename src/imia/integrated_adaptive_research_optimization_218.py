"""Milestone 218: integrated adaptive research optimization cycle.

Composes the transparent allocator (216) and feedback controller (217). Feedback
changes planning scores only; it never marks a task complete or advances proof state.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
import json
import math
from typing import Iterable

from imia.six_problem_research_prioritization_216 import (
    ResearchTask, ResearchAllocationPlan, build_research_allocation_plan,
    validate_research_allocation_plan,
)
from imia.adaptive_research_feedback_controller_217 import (
    ResearchObservation, AdaptiveFeedbackReport, build_adaptive_feedback_report,
    validate_adaptive_feedback_report,
)

def _digest(value: object) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

@dataclass(frozen=True)
class TaskOptimizationAdjustment:
    task_id: str
    original_urgency: float
    revised_urgency: float
    original_feasibility: float
    revised_feasibility: float
    feedback_priority_adjustment: float
    stalled: bool
    recommendation: str

@dataclass(frozen=True)
class AdaptiveResearchOptimizationCycle:
    cycle_id: str
    iteration: int
    parent_cycle_sha256: str
    initial_plan: ResearchAllocationPlan
    feedback_report: AdaptiveFeedbackReport
    adjustments: tuple[TaskOptimizationAdjustment, ...]
    revised_plan: ResearchAllocationPlan
    completed_task_ids: tuple[str, ...]
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    cycle_sha256: str

def run_adaptive_research_optimization_cycle(
    tasks: Iterable[ResearchTask],
    observations: Iterable[ResearchObservation],
    *,
    resource_capacity: tuple[tuple[str, float], ...],
    completed_task_ids: tuple[str, ...] = (),
    history: tuple[ResearchObservation, ...] = (),
    cycle_id: str,
    iteration: int = 1,
    parent_cycle_sha256: str = "",
    low_yield_ratio: float = 0.5,
    stall_threshold: int = 2,
    max_adjustment: float = 10.0,
) -> AdaptiveResearchOptimizationCycle:
    """Run allocation -> feedback -> bounded score update -> reallocation.

    Completed tasks are supplied explicitly by the caller. Merely observing a task,
    resolving a blocker, or receiving a favorable score never completes it.
    """
    if not isinstance(cycle_id, str) or not cycle_id.strip():
        raise ValueError("cycle_id must be a non-empty string")
    if isinstance(iteration, bool) or not isinstance(iteration, int) or iteration < 1:
        raise ValueError("iteration must be a positive integer")
    if not isinstance(parent_cycle_sha256, str):
        raise ValueError("parent_cycle_sha256 must be a string")
    if iteration == 1 and parent_cycle_sha256:
        raise ValueError("first iteration cannot have a parent cycle digest")
    if iteration > 1 and (len(parent_cycle_sha256) != 64 or
                           any(c not in "0123456789abcdef" for c in parent_cycle_sha256)):
        raise ValueError("subsequent iterations require a lowercase SHA-256 parent digest")

    task_rows = tuple(tasks)
    observations_rows = tuple(observations)
    initial = build_research_allocation_plan(
        task_rows, resource_capacity=resource_capacity,
        completed_task_ids=completed_task_ids,
    )
    feedback = build_adaptive_feedback_report(
        initial, observations_rows, history=history,
        low_yield_ratio=low_yield_ratio, stall_threshold=stall_threshold,
        max_adjustment=max_adjustment,
    )
    feedback_by_id = {item.task_id: item for item in feedback.feedback}
    adjustments = []
    revised_tasks = []
    for task in task_rows:
        item = feedback_by_id.get(task.task_id)
        if item is None:
            revised_tasks.append(task)
            continue
        # Convert [-10,+10] feedback into at most +/-0.20 urgency movement.
        urgency_delta = item.priority_adjustment / 50.0
        revised_urgency = min(1.0, max(0.0, task.urgency + urgency_delta))
        # Stalled work receives a conservative feasibility reduction; never below 0.
        feasibility_delta = -0.10 if item.stalled else 0.0
        revised_feasibility = min(1.0, max(0.0, task.feasibility + feasibility_delta))
        revised_tasks.append(replace(
            task, urgency=round(revised_urgency, 6),
            feasibility=round(revised_feasibility, 6),
        ))
        adjustments.append(TaskOptimizationAdjustment(
            task.task_id, task.urgency, round(revised_urgency, 6),
            task.feasibility, round(revised_feasibility, 6),
            item.priority_adjustment, item.stalled, item.recommendation,
        ))
    revised = build_research_allocation_plan(
        tuple(revised_tasks), resource_capacity=resource_capacity,
        completed_task_ids=completed_task_ids,
    )
    validate_research_allocation_plan(initial)
    validate_research_allocation_plan(revised)
    validate_adaptive_feedback_report(feedback)
    fields = dict(
        cycle_id=cycle_id,
        iteration=iteration,
        parent_cycle_sha256=parent_cycle_sha256,
        initial_plan=initial,
        feedback_report=feedback,
        adjustments=tuple(adjustments),
        revised_plan=revised,
        completed_task_ids=tuple(sorted(completed_task_ids)),
        proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED",
        claim_state_mutated=False,
    )
    return AdaptiveResearchOptimizationCycle(
        **fields, cycle_sha256=_digest(fields)
    )

def validate_adaptive_research_optimization_cycle(
    cycle: AdaptiveResearchOptimizationCycle,
) -> bool:
    if not isinstance(cycle, AdaptiveResearchOptimizationCycle):
        raise ValueError("AdaptiveResearchOptimizationCycle required")
    validate_research_allocation_plan(cycle.initial_plan)
    validate_research_allocation_plan(cycle.revised_plan)
    validate_adaptive_feedback_report(cycle.feedback_report)
    fields = {key: value for key, value in asdict(cycle).items()
              if key != "cycle_sha256"}
    if _digest(fields) != cycle.cycle_sha256:
        raise ValueError("optimization cycle digest mismatch")
    if (cycle.proof_validity, cycle.theorem_resolution,
        cycle.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("optimization cycle cannot promote proof or theorem state")
    if cycle.initial_plan.plan_sha256 != cycle.feedback_report.source_plan_sha256:
        raise ValueError("feedback report does not reference initial allocation plan")
    if cycle.completed_task_ids != cycle.initial_plan.completed_task_ids:
        raise ValueError("completed task ledger mismatch")
    if cycle.completed_task_ids != cycle.revised_plan.completed_task_ids:
        raise ValueError("optimization cannot mutate completed task ledger")
    return True
