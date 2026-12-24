"""Evidence-aware action planning for autonomous research.

The planner ranks caller-proposed actions. It never executes actions, grants
operational approval, promotes knowledge, or establishes scientific truth.
"""
from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass
from typing import Any

from imia.open_research_policy import EXPLORATORY_ACTIONS

SCHEMA = "imia.research-action-plan.v1"


@dataclass(frozen=True)
class ResearchCandidate:
    candidate_id: str
    question_id: str
    action: str
    information_gain: float
    uncertainty_reduction: float
    feasibility: float
    risk: float
    estimated_cost: float
    unresolved: bool = True
    requires_approval: bool = False

    def validate(self) -> list[str]:
        errors: list[str] = []
        for name in ("candidate_id", "question_id", "action"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{name} must be a non-empty string")
        if not isinstance(self.action, str) or self.action not in EXPLORATORY_ACTIONS:
            errors.append("action must be a registered exploratory action")
        for name in ("information_gain", "uncertainty_reduction", "feasibility", "risk"):
            value = getattr(self, name)
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(value) or not 0.0 <= value <= 1.0):
                errors.append(f"{name} must be finite and between 0 and 1")
        if (isinstance(self.estimated_cost, bool)
                or not isinstance(self.estimated_cost, (int, float))
                or not math.isfinite(self.estimated_cost) or self.estimated_cost < 0):
            errors.append("estimated_cost must be finite and non-negative")
        if type(self.unresolved) is not bool or type(self.requires_approval) is not bool:
            errors.append("unresolved and requires_approval must be booleans")
        return errors


@dataclass(frozen=True)
class PlannerWeights:
    information_gain: float = 1.0
    uncertainty_reduction: float = 1.0
    feasibility: float = 1.0
    risk_penalty: float = 0.5
    cost_penalty: float = 0.25

    def validate(self) -> list[str]:
        errors = []
        for name, value in asdict(self).items():
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(value) or value < 0):
                errors.append(f"{name} must be finite and non-negative")
        if not any(asdict(self).values()):
            errors.append("at least one planner weight must be positive")
        return errors


def plan_research_actions(
    candidates: Iterable[ResearchCandidate],
    *,
    available_budget: float,
    max_actions: int = 5,
    max_risk: float = 0.8,
    weights: PlannerWeights = PlannerWeights(),
    approved_priority_overrides: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Select a deterministic, risk-bounded set under a cumulative budget.

    Optional priority adjustments are caller-supplied approved values, bounded
    to [-0.25, 0.25]. They affect ranking only; they do not authorize execution.
    """
    if (isinstance(available_budget, bool)
            or not isinstance(available_budget, (int, float))
            or not math.isfinite(available_budget) or available_budget < 0):
        raise ValueError("available_budget must be finite and non-negative")
    if isinstance(max_actions, bool) or not isinstance(max_actions, int) or max_actions < 1:
        raise ValueError("max_actions must be a positive integer")
    if (isinstance(max_risk, bool) or not isinstance(max_risk, (int, float))
            or not math.isfinite(max_risk) or not 0 <= max_risk <= 1):
        raise ValueError("max_risk must be between 0 and 1")
    if not isinstance(weights, PlannerWeights) or weights.validate():
        raise ValueError("weights must be valid PlannerWeights")
    if approved_priority_overrides is None:
        approved_priority_overrides = {}
    if not isinstance(approved_priority_overrides, Mapping):
        raise TypeError("approved_priority_overrides must be a mapping")
    priority_values: dict[str, float] = {}
    for action, adjustment in approved_priority_overrides.items():
        if not isinstance(action, str) or action not in EXPLORATORY_ACTIONS:
            raise ValueError("priority override keys must be registered actions")
        if (isinstance(adjustment, bool) or not isinstance(adjustment, (int, float))
                or not math.isfinite(adjustment) or not -0.25 <= adjustment <= 0.25):
            raise ValueError("approved priority adjustments must be between -0.25 and 0.25")
        priority_values[action] = float(adjustment)

    items = list(candidates)
    if any(not isinstance(item, ResearchCandidate) for item in items):
        raise TypeError("candidates must contain ResearchCandidate values")
    for item in items:
        errors = item.validate()
        if errors:
            raise ValueError(f"invalid candidate {item.candidate_id!r}: {errors}")
    ids = [item.candidate_id for item in items]
    if len(ids) != len(set(ids)):
        raise ValueError("candidate_id values must be unique")

    ranked = []
    rejected = []
    for candidate in items:
        reasons = []
        if not candidate.unresolved:
            reasons.append("QUESTION_ALREADY_RESOLVED")
        if candidate.risk > max_risk:
            reasons.append("RISK_LIMIT")
        if candidate.estimated_cost > available_budget:
            reasons.append("BUDGET_LIMIT")
        if reasons:
            rejected.append({"candidate_id": candidate.candidate_id,
                             "decision": "INELIGIBLE", "reasons": reasons})
            continue
        cost_ratio = (candidate.estimated_cost / available_budget
                      if available_budget > 0 else 0.0)
        priority_adjustment = priority_values.get(candidate.action, 0.0)
        score = (
            priority_adjustment
            + weights.information_gain * candidate.information_gain
            * weights.uncertainty_reduction * candidate.uncertainty_reduction
            * weights.feasibility * candidate.feasibility
            - weights.risk_penalty * candidate.risk
            - weights.cost_penalty * cost_ratio
        )
        ranked.append({
            "candidate_id": candidate.candidate_id,
            "question_id": candidate.question_id,
            "action": candidate.action,
            "score": round(score, 12),
            "estimated_cost": float(candidate.estimated_cost),
            "risk": float(candidate.risk),
            "requires_approval": candidate.requires_approval,
            "selection_status": "PROPOSED_REQUIRES_APPROVAL" if candidate.requires_approval
                                else "PROPOSED",
            "score_components": {
                "information_gain": float(candidate.information_gain),
                "uncertainty_reduction": float(candidate.uncertainty_reduction),
                "feasibility": float(candidate.feasibility),
                "risk_penalty": round(weights.risk_penalty * candidate.risk, 12),
                "normalized_cost_penalty": round(weights.cost_penalty * cost_ratio, 12),
                "approved_priority_adjustment": priority_adjustment,
            },
        })

    ranked.sort(key=lambda item: (-item["score"], item["candidate_id"]))
    selected = []
    remaining = float(available_budget)
    for item in ranked:
        if len(selected) >= max_actions:
            rejected.append({"candidate_id": item["candidate_id"],
                             "decision": "INELIGIBLE", "reasons": ["MAX_ACTIONS_LIMIT"]})
        elif item["estimated_cost"] > remaining:
            rejected.append({"candidate_id": item["candidate_id"],
                             "decision": "INELIGIBLE",
                             "reasons": ["CUMULATIVE_BUDGET_LIMIT"]})
        else:
            selected.append(item)
            remaining -= item["estimated_cost"]

    return {
        "schema": SCHEMA, "selected": selected, "rejected": rejected,
        "candidate_count": len(items), "eligible_count": len(ranked),
        "selected_count": len(selected),
        "total_selected_cost": round(sum(x["estimated_cost"] for x in selected), 12),
        "available_budget": float(available_budget), "remaining_budget": round(remaining, 12),
        "max_risk": float(max_risk), "weights": asdict(weights),
        "approved_priority_overrides": priority_values,
        "selection_is_execution": False, "approval_granted": False,
        "knowledge_promoted": False, "scientific_truth_established": False,
        "score_is_probability": False,
        "requires_policy_review_before_execution": True,
    }
