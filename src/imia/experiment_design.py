"""Transparent proposal and ranking of caller-specified computational experiments.

This module does not infer scientific models from natural-language hypotheses.
Callers must provide explicit bounded problem encodings and design assessments.
Ranking scores are decision heuristics, not calibrated information gain.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Iterable

from imia.adaptive_research import ResearchPlan
from imia.experiment_research_integration import (
    ComputationalExperimentSpec,
    enqueue_computational_experiment,
)

SCHEMA = "imia.experiment-design-proposal.v1"
WEIGHTS = {
    "expected_information_gain": 0.35,
    "hypothesis_relevance": 0.25,
    "execution_feasibility": 0.25,
    "risk": -0.10,
    "normalized_cost": -0.05,
}


@dataclass(frozen=True)
class ExperimentDesignCandidate:
    candidate_id: str
    hypothesis_id: str
    spec: ComputationalExperimentSpec
    assumptions: tuple[str, ...]
    variables: tuple[str, ...]
    expected_outcomes: tuple[str, ...]
    measured_outputs: tuple[str, ...]
    expected_information_gain: float
    hypothesis_relevance: float
    execution_feasibility: float
    risk: float

    def validate(self) -> list[str]:
        errors: list[str] = []
        for field_name, value in (
            ("candidate_id", self.candidate_id),
            ("hypothesis_id", self.hypothesis_id),
        ):
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{field_name} must be non-empty")
        errors.extend(f"spec: {error}" for error in self.spec.validate())
        for name, values in (
            ("assumptions", self.assumptions),
            ("variables", self.variables),
            ("expected_outcomes", self.expected_outcomes),
            ("measured_outputs", self.measured_outputs),
        ):
            if not isinstance(values, tuple) or not values:
                errors.append(f"{name} must be a non-empty tuple")
            elif any(not isinstance(item, str) or not item.strip() for item in values):
                errors.append(f"{name} entries must be non-empty strings")
        for name, value in (
            ("expected_information_gain", self.expected_information_gain),
            ("hypothesis_relevance", self.hypothesis_relevance),
            ("execution_feasibility", self.execution_feasibility),
            ("risk", self.risk),
        ):
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(value) or not 0 <= value <= 1):
                errors.append(f"{name} must be finite and between 0 and 1")
        return errors


def _score(candidate: ExperimentDesignCandidate, budget: float) -> float:
    normalized_cost = min(1.0, candidate.spec.estimated_cost / budget) if budget > 0 else 1.0
    return (
        WEIGHTS["expected_information_gain"] * candidate.expected_information_gain
        + WEIGHTS["hypothesis_relevance"] * candidate.hypothesis_relevance
        + WEIGHTS["execution_feasibility"] * candidate.execution_feasibility
        + WEIGHTS["risk"] * candidate.risk
        + WEIGHTS["normalized_cost"] * normalized_cost
    )


def enqueue_selected_experiment(
    plan: ResearchPlan,
    ranking: dict[str, Any],
    *,
    priority: int = 0,
    parent_task_id: str | None = None,
) -> ResearchPlan:
    """Enqueue only the candidate explicitly selected by the ranking result."""
    if not isinstance(ranking, dict) or ranking.get("schema") != SCHEMA:
        raise ValueError("unsupported experiment-design ranking")
    selected_id = ranking.get("selected_candidate_id")
    if not isinstance(selected_id, str) or not selected_id:
        raise ValueError("ranking contains no eligible selected candidate")
    matches = [
        item for item in ranking.get("ranked_candidates", [])
        if isinstance(item, dict) and item.get("candidate_id") == selected_id
    ]
    if len(matches) != 1 or matches[0].get("selection_status") != "ELIGIBLE":
        raise ValueError("selected candidate is missing or not eligible")
    spec = matches[0].get("spec")
    if not isinstance(spec, ComputationalExperimentSpec):
        raise ValueError("selected candidate has no valid computational experiment spec")
    return enqueue_computational_experiment(
        plan, spec, priority=priority, parent_task_id=parent_task_id
    )


def rank_experiment_designs(
    candidates: Iterable[ExperimentDesignCandidate],
    *,
    budget: float,
    minimum_score: float = 0.0,
) -> dict[str, Any]:
    """Rank explicit candidates using declared heuristic assessments.

    Selection is deterministic: descending heuristic score, then lower cost,
    then candidate ID. Candidates exceeding budget or minimum score are not
    selectable. No score is represented as a probability or measured gain.
    """
    if (isinstance(budget, bool) or not isinstance(budget, (int, float))
            or not math.isfinite(budget) or budget < 0):
        raise ValueError("budget must be finite and non-negative")
    if (isinstance(minimum_score, bool) or not isinstance(minimum_score, (int, float))
            or not math.isfinite(minimum_score)):
        raise ValueError("minimum_score must be finite")
    items = tuple(candidates)
    errors: list[str] = []
    ids: set[str] = set()
    for candidate in items:
        errors.extend(f"{candidate.candidate_id}: {error}" for error in candidate.validate())
        if candidate.candidate_id in ids:
            errors.append(f"duplicate candidate_id: {candidate.candidate_id}")
        ids.add(candidate.candidate_id)
    if errors:
        raise ValueError("; ".join(errors))

    ranked = sorted(
        (
            {
                "candidate_id": candidate.candidate_id,
                "hypothesis_id": candidate.hypothesis_id,
                "task_id": candidate.spec.task_id,
                "question": candidate.spec.question,
                "assumptions": list(candidate.assumptions),
                "variables": list(candidate.variables),
                "expected_outcomes": list(candidate.expected_outcomes),
                "measured_outputs": list(candidate.measured_outputs),
                "estimated_cost": candidate.spec.estimated_cost,
                "score": _score(candidate, budget),
                "score_components": {
                    "expected_information_gain": candidate.expected_information_gain,
                    "hypothesis_relevance": candidate.hypothesis_relevance,
                    "execution_feasibility": candidate.execution_feasibility,
                    "risk": candidate.risk,
                    "normalized_cost": (
                        min(1.0, candidate.spec.estimated_cost / budget)
                        if budget > 0 else 1.0
                    ),
                },
                "selection_status": (
                    "ELIGIBLE"
                    if candidate.spec.estimated_cost <= budget
                    and _score(candidate, budget) >= minimum_score
                    else "NOT_SELECTED"
                ),
                "spec": candidate.spec,
            }
            for candidate in items
        ),
        key=lambda item: (-item["score"], item["estimated_cost"], item["candidate_id"]),
    )
    selected = next((item for item in ranked if item["selection_status"] == "ELIGIBLE"), None)
    return {
        "schema": SCHEMA,
        "ranking_method": "declared_weighted_heuristic_v1",
        "weights": dict(WEIGHTS),
        "budget": budget,
        "minimum_score": minimum_score,
        "selected_candidate_id": selected["candidate_id"] if selected else None,
        "ranked_candidates": ranked,
        "selection_is_automatic_execution": False,
        "score_is_calibrated_probability": False,
        "scientific_truth_established": False,
    }
