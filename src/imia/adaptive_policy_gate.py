"""Evidence-gated review of proposed adaptive research policies.

This module compares paired benchmark Brier scores for a candidate and a
baseline policy. A passing gate creates a review recommendation only; it
never activates or updates a policy.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable

SCHEMA = "imia.adaptive-policy-gate.v1"
PARTITIONS = ("TRAIN", "HOLDOUT")


@dataclass(frozen=True)
class PolicyBenchmarkObservation:
    case_id: str
    policy_id: str
    partition: str
    brier_score: float

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not isinstance(self.case_id, str) or not self.case_id.strip():
            errors.append("case_id must be non-empty")
        if not isinstance(self.policy_id, str) or not self.policy_id.strip():
            errors.append("policy_id must be non-empty")
        if self.partition not in PARTITIONS:
            errors.append("partition must be TRAIN or HOLDOUT")
        if (isinstance(self.brier_score, bool)
                or not isinstance(self.brier_score, (int, float))
                or not math.isfinite(self.brier_score)
                or not 0 <= self.brier_score <= 2):
            errors.append("brier_score must be finite and between 0 and 2")
        return errors


def _paired_scores(
    observations: tuple[PolicyBenchmarkObservation, ...],
    policy_id: str,
    partition: str,
) -> dict[str, float]:
    selected = [item for item in observations
                if item.policy_id == policy_id and item.partition == partition]
    return {item.case_id: float(item.brier_score) for item in selected}


def evaluate_policy_change(
    observations: Iterable[PolicyBenchmarkObservation],
    *,
    baseline_policy_id: str,
    candidate_policy_id: str,
    minimum_train_cases: int = 10,
    minimum_holdout_cases: int = 20,
    minimum_improvement: float = 0.01,
) -> dict[str, object]:
    """Evaluate paired baseline/candidate scores and return a review-only gate."""
    if not isinstance(baseline_policy_id, str) or not baseline_policy_id.strip():
        raise ValueError("baseline_policy_id must be non-empty")
    if not isinstance(candidate_policy_id, str) or not candidate_policy_id.strip():
        raise ValueError("candidate_policy_id must be non-empty")
    if baseline_policy_id == candidate_policy_id:
        raise ValueError("baseline and candidate policy IDs must differ")
    for name, value in (("minimum_train_cases", minimum_train_cases),
                        ("minimum_holdout_cases", minimum_holdout_cases)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    if (isinstance(minimum_improvement, bool)
            or not isinstance(minimum_improvement, (int, float))
            or not math.isfinite(minimum_improvement)
            or not 0 <= minimum_improvement <= 2):
        raise ValueError("minimum_improvement must be finite and between 0 and 2")

    items = tuple(observations)
    if any(not isinstance(item, PolicyBenchmarkObservation) for item in items):
        raise ValueError("every observation must be a PolicyBenchmarkObservation")
    errors = [error for item in items for error in item.validate()]
    if errors:
        raise ValueError("; ".join(errors))
    keys = [(item.case_id, item.policy_id, item.partition) for item in items]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate policy observation for case, policy and partition")
    if any(item.policy_id not in (baseline_policy_id, candidate_policy_id) for item in items):
        raise ValueError("observations contain an unrelated policy ID")

    train_base = _paired_scores(items, baseline_policy_id, "TRAIN")
    train_candidate = _paired_scores(items, candidate_policy_id, "TRAIN")
    hold_base = _paired_scores(items, baseline_policy_id, "HOLDOUT")
    hold_candidate = _paired_scores(items, candidate_policy_id, "HOLDOUT")
    train_paired = set(train_base) == set(train_candidate)
    hold_paired = set(hold_base) == set(hold_candidate)
    train_case_ids = set(train_base) | set(train_candidate)
    hold_case_ids = set(hold_base) | set(hold_candidate)
    split_overlap = train_case_ids & hold_case_ids
    train_count = len(train_base) if train_paired else 0
    hold_count = len(hold_base) if hold_paired else 0

    def mean(values: dict[str, float]) -> float | None:
        return sum(values.values()) / len(values) if values else None

    train_base_mean = mean(train_base) if train_paired else None
    train_candidate_mean = mean(train_candidate) if train_paired else None
    train_improvement = (
        train_base_mean - train_candidate_mean
        if train_base_mean is not None and train_candidate_mean is not None else None
    )
    base_mean = mean(hold_base) if hold_paired else None
    candidate_mean = mean(hold_candidate) if hold_paired else None
    improvement = (base_mean - candidate_mean
                   if base_mean is not None and candidate_mean is not None else None)
    reasons: list[str] = []
    if not train_paired:
        reasons.append("TRAIN_CASES_NOT_PAIRED")
    if not hold_paired:
        reasons.append("HOLDOUT_CASES_NOT_PAIRED")
    if split_overlap:
        reasons.append("TRAIN_HOLDOUT_CASE_OVERLAP")
    if train_count < minimum_train_cases:
        reasons.append("INSUFFICIENT_TRAIN_CASES")
    if hold_count < minimum_holdout_cases:
        reasons.append("INSUFFICIENT_HOLDOUT_CASES")
    if improvement is None or improvement < minimum_improvement:
        reasons.append("HOLDOUT_IMPROVEMENT_BELOW_THRESHOLD")

    passed = not reasons
    return {
        "schema": SCHEMA,
        "baseline_policy_id": baseline_policy_id,
        "candidate_policy_id": candidate_policy_id,
        "train_paired_cases": train_count,
        "holdout_paired_cases": hold_count,
        "minimum_train_cases": minimum_train_cases,
        "minimum_holdout_cases": minimum_holdout_cases,
        "train_holdout_overlap_case_count": len(split_overlap),
        "baseline_train_mean_brier": train_base_mean,
        "candidate_train_mean_brier": train_candidate_mean,
        "train_brier_improvement": train_improvement,
        "baseline_holdout_mean_brier": base_mean,
        "candidate_holdout_mean_brier": candidate_mean,
        "holdout_brier_improvement": improvement,
        "minimum_improvement": float(minimum_improvement),
        "gate_status": "ELIGIBLE_FOR_INDEPENDENT_REVIEW" if passed else "BLOCKED",
        "blocking_reasons": reasons,
        "policy_activated": False,
        "policy_updated": False,
        "knowledge_promoted": False,
        "scientific_truth_established": False,
    }
