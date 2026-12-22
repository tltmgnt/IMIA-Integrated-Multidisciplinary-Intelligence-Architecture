"""Milestone 217: auditable adaptive research feedback controller.

The controller compares caller-attested observations with planning expectations and
emits bounded priority adjustments. It does not execute research or verify evidence.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from typing import Iterable

from imia.six_problem_research_prioritization_216 import (
    ResearchAllocationPlan, validate_research_allocation_plan,
)

def _digest(value: object) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def _nonempty(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")

def _finite_nonnegative(value: float, field: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be numeric")
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{field} must be finite and non-negative")

@dataclass(frozen=True)
class ResearchObservation:
    task_id: str
    observation_id: str
    source_revision: str
    evidence_reference: str
    observed_at: str
    expected_evidence_yield: float
    actual_evidence_yield: float
    expected_resource_units: float
    actual_resource_units: float
    blocker_resolved: bool

    def validate(self) -> "ResearchObservation":
        for field in ("task_id", "observation_id", "source_revision",
                      "evidence_reference", "observed_at"):
            _nonempty(getattr(self, field), field)
        for field in ("expected_evidence_yield", "actual_evidence_yield",
                      "expected_resource_units", "actual_resource_units"):
            _finite_nonnegative(getattr(self, field), field)
        if self.expected_evidence_yield > 1 or self.actual_evidence_yield > 1:
            raise ValueError("evidence yield must be between 0 and 1")
        if not isinstance(self.blocker_resolved, bool):
            raise ValueError("blocker_resolved must be boolean")
        return self

@dataclass(frozen=True)
class TaskFeedback:
    task_id: str
    evidence_yield_delta: float
    resource_efficiency: float
    low_yield_streak: int
    stalled: bool
    priority_adjustment: float
    recommendation: str
    observation_ids: tuple[str, ...]

@dataclass(frozen=True)
class AdaptiveFeedbackReport:
    source_plan_sha256: str
    feedback: tuple[TaskFeedback, ...]
    observed_task_ids: tuple[str, ...]
    unobserved_task_ids: tuple[str, ...]
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    report_sha256: str

def build_adaptive_feedback_report(
    plan: ResearchAllocationPlan,
    observations: Iterable[ResearchObservation],
    *,
    history: tuple[ResearchObservation, ...] = (),
    low_yield_ratio: float = 0.5,
    stall_threshold: int = 2,
    max_adjustment: float = 10.0,
) -> AdaptiveFeedbackReport:
    """Create deterministic, bounded feedback; history is oldest-to-newest."""
    validate_research_allocation_plan(plan)
    _finite_nonnegative(low_yield_ratio, "low_yield_ratio")
    _finite_nonnegative(max_adjustment, "max_adjustment")
    if low_yield_ratio > 1:
        raise ValueError("low_yield_ratio must be between 0 and 1")
    if isinstance(stall_threshold, bool) or not isinstance(stall_threshold, int) or stall_threshold < 1:
        raise ValueError("stall_threshold must be a positive integer")
    if not isinstance(history, tuple):
        raise ValueError("history must be a tuple")

    plan_ids = {item.task_id for item in plan.rankings}
    current = tuple(observations)
    all_rows = tuple(history) + current
    seen_ids: set[str] = set()
    for row in all_rows:
        row.validate()
        if row.task_id not in plan_ids:
            raise ValueError(f"unknown task_id: {row.task_id}")
        if row.observation_id in seen_ids:
            raise ValueError("duplicate observation_id across history and current batch")
        seen_ids.add(row.observation_id)
    current_ids = [row.task_id for row in current]
    if len(current_ids) != len(set(current_ids)):
        raise ValueError("at most one current observation per task is allowed")

    grouped: dict[str, list[ResearchObservation]] = {}
    for row in all_rows:
        grouped.setdefault(row.task_id, []).append(row)
    latest_current = {row.task_id: row for row in current}
    feedback = []
    for task_id in sorted(latest_current):
        rows = grouped[task_id]
        row = latest_current[task_id]
        ratios = [r.actual_evidence_yield / r.expected_evidence_yield
                  if r.expected_evidence_yield > 0 else
                  (1.0 if r.actual_evidence_yield > 0 else 0.0) for r in rows]
        streak = 0
        for ratio in reversed(ratios):
            if ratio < low_yield_ratio:
                streak += 1
            else:
                break
        stalled = streak >= stall_threshold and not row.blocker_resolved
        delta = row.actual_evidence_yield - row.expected_evidence_yield
        efficiency = (row.expected_resource_units / row.actual_resource_units
                      if row.actual_resource_units > 0 else
                      (1.0 if row.expected_resource_units == 0 else 0.0))
        # Transparent bounded rule: yield delta contributes up to half the range;
        # repeated low yield and unresolved blockers add a bounded penalty.
        adjustment = max(-max_adjustment, min(max_adjustment, delta * max_adjustment))
        if stalled:
            adjustment -= max_adjustment * 0.5
        adjustment = max(-max_adjustment, min(max_adjustment, adjustment))
        if stalled:
            recommendation = "PAUSE_AND_REASSESS_METHOD"
        elif not row.blocker_resolved:
            recommendation = "CONTINUE_BLOCKER_REMEDIATION"
        elif delta < 0:
            recommendation = "REVIEW_ASSUMPTIONS_AND_REPLAN"
        else:
            recommendation = "RETAIN_PLAN_AND_REASSESS_AFTER_NEXT_OBSERVATION"
        feedback.append(TaskFeedback(
            task_id, round(delta, 6), round(efficiency, 6), streak, stalled,
            round(adjustment, 6), recommendation,
            tuple(r.observation_id for r in rows),
        ))

    fields = dict(
        source_plan_sha256=plan.plan_sha256,
        feedback=tuple(feedback),
        observed_task_ids=tuple(sorted(latest_current)),
        unobserved_task_ids=tuple(sorted(plan_ids - set(latest_current))),
        proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED",
        claim_state_mutated=False,
    )
    return AdaptiveFeedbackReport(**fields, report_sha256=_digest(fields))

def validate_adaptive_feedback_report(report: AdaptiveFeedbackReport) -> bool:
    if not isinstance(report, AdaptiveFeedbackReport):
        raise ValueError("AdaptiveFeedbackReport required")
    fields = {key: value for key, value in asdict(report).items()
              if key != "report_sha256"}
    if _digest(fields) != report.report_sha256:
        raise ValueError("feedback report digest mismatch")
    if (report.proof_validity, report.theorem_resolution,
        report.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("feedback cannot promote proof or theorem state")
    if any(abs(item.priority_adjustment) > 10 for item in report.feedback):
        raise ValueError("priority adjustment exceeds controller bound")
    return True
