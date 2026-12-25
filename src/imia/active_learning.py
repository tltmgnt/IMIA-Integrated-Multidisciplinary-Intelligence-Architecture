"""Expected-information-gain experiment selection for declared finite hypotheses.

The selector ranks caller-supplied experiment likelihood models. It does not run
experiments, validate observations, or establish causal or scientific truth.
"""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

SCHEMA = "imia.active-learning-recommendation.v1"


@dataclass(frozen=True)
class ExperimentCandidate:
    experiment_id: str
    likelihoods: Mapping[str, Mapping[str, float]]
    cost: float = 0.0
    risk: float = 0.0
    feasible: bool = True

    def validate(self, hypothesis_ids: set[str]) -> list[str]:
        errors = []
        if not isinstance(self.experiment_id, str) or not self.experiment_id.strip():
            errors.append("experiment_id is required")
        if not isinstance(self.likelihoods, Mapping) or set(self.likelihoods) != hypothesis_ids:
            errors.append("likelihoods must define exactly one outcome distribution per hypothesis")
        else:
            outcome_sets = []
            for hypothesis_id, distribution in self.likelihoods.items():
                if not isinstance(distribution, Mapping) or not distribution:
                    errors.append(f"{hypothesis_id}: outcome distribution must be non-empty")
                    continue
                if any(not isinstance(label, str) or not label.strip()
                       for label in distribution):
                    errors.append(f"{hypothesis_id}: outcome labels must be non-empty strings")
                values = list(distribution.values())
                if any(isinstance(p, bool) or not isinstance(p, (int, float))
                       or not math.isfinite(p) or p < 0 or p > 1 for p in values):
                    errors.append(f"{hypothesis_id}: probabilities must be finite and in [0, 1]")
                elif not math.isclose(sum(values), 1.0, rel_tol=1e-9, abs_tol=1e-9):
                    errors.append(f"{hypothesis_id}: outcome probabilities must sum to 1")
                outcome_sets.append(set(distribution))
            if outcome_sets and any(items != outcome_sets[0] for items in outcome_sets[1:]):
                errors.append("all hypotheses must use the same outcome labels")
        if (isinstance(self.cost, bool) or not isinstance(self.cost, (int, float))
                or not math.isfinite(self.cost) or self.cost < 0):
            errors.append("cost must be finite and non-negative")
        if (isinstance(self.risk, bool) or not isinstance(self.risk, (int, float))
                or not math.isfinite(self.risk) or not 0 <= self.risk <= 1):
            errors.append("risk must be finite and between 0 and 1")
        if type(self.feasible) is not bool:
            errors.append("feasible must be boolean")
        return errors


def _entropy(probabilities: Sequence[float]) -> float:
    return -sum(p * math.log2(p) for p in probabilities if p > 0)


def rank_experiments(
    priors: Mapping[str, float],
    candidates: Sequence[ExperimentCandidate],
    *,
    cost_weight: float = 0.0,
    risk_weight: float = 0.0,
    max_cost: float = math.inf,
    max_risk: float = 1.0,
) -> dict[str, Any]:
    """Rank feasible experiments by expected entropy reduction minus penalties."""
    if not isinstance(priors, Mapping) or not priors:
        raise ValueError("priors must be a non-empty mapping")
    if any(not isinstance(k, str) or not k.strip() for k in priors):
        raise ValueError("hypothesis IDs must be non-empty strings")
    prior_values = list(priors.values())
    if any(isinstance(p, bool) or not isinstance(p, (int, float))
           or not math.isfinite(p) or p < 0 or p > 1 for p in prior_values):
        raise ValueError("prior probabilities must be finite and in [0, 1]")
    if not math.isclose(sum(prior_values), 1.0, rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError("prior probabilities must sum to 1")
    for name, value in (("cost_weight", cost_weight), ("risk_weight", risk_weight)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{name} must be finite and non-negative")
    if (isinstance(max_cost, bool) or not isinstance(max_cost, (int, float))
            or max_cost < 0 or math.isnan(max_cost)):
        raise ValueError("max_cost must be non-negative")
    if isinstance(max_risk, bool) or not isinstance(max_risk, (int, float)) or not 0 <= max_risk <= 1:
        raise ValueError("max_risk must be between 0 and 1")
    if not isinstance(candidates, Sequence):
        raise TypeError("candidates must be a sequence")
    ids = [item.experiment_id for item in candidates if isinstance(item, ExperimentCandidate)]
    if len(ids) != len(set(ids)):
        raise ValueError("experiment IDs must be unique")

    hypotheses = set(priors)
    prior_entropy = _entropy(prior_values)
    ranked = []
    rejected = []
    for candidate in candidates:
        if not isinstance(candidate, ExperimentCandidate):
            raise TypeError("candidates must contain ExperimentCandidate values")
        errors = candidate.validate(hypotheses)
        if errors:
            raise ValueError(f"{candidate.experiment_id}: {'; '.join(errors)}")
        reasons = []
        if not candidate.feasible:
            reasons.append("DECLARED_INFEASIBLE")
        if candidate.cost > max_cost:
            reasons.append("COST_LIMIT")
        if candidate.risk > max_risk:
            reasons.append("RISK_LIMIT")
        if reasons:
            rejected.append({"experiment_id": candidate.experiment_id, "reasons": reasons})
            continue

        outcome_labels = sorted(next(iter(candidate.likelihoods.values())))
        expected_entropy = 0.0
        outcome_details = []
        for outcome in outcome_labels:
            probability = sum(
                float(priors[hypothesis]) * float(candidate.likelihoods[hypothesis][outcome])
                for hypothesis in sorted(hypotheses)
            )
            if probability <= 0:
                continue
            posterior = {
                hypothesis: (
                    float(priors[hypothesis]) * float(candidate.likelihoods[hypothesis][outcome])
                    / probability
                )
                for hypothesis in sorted(hypotheses)
            }
            posterior_entropy = _entropy(list(posterior.values()))
            expected_entropy += probability * posterior_entropy
            outcome_details.append({
                "outcome": outcome,
                "predictive_probability": probability,
                "posterior": posterior,
                "posterior_entropy_bits": posterior_entropy,
            })
        information_gain = max(0.0, prior_entropy - expected_entropy)
        utility = information_gain - cost_weight * float(candidate.cost) - risk_weight * float(candidate.risk)
        ranked.append({
            "experiment_id": candidate.experiment_id,
            "expected_information_gain_bits": information_gain,
            "expected_posterior_entropy_bits": expected_entropy,
            "prior_entropy_bits": prior_entropy,
            "cost": float(candidate.cost),
            "risk": float(candidate.risk),
            "utility": utility,
            "outcomes": outcome_details,
            "selection_status": "RECOMMENDED_NOT_EXECUTED",
        })
    ranked.sort(key=lambda item: (-item["utility"], -item["expected_information_gain_bits"], item["experiment_id"]))
    return {
        "schema": SCHEMA,
        "recommendations": ranked,
        "rejected": rejected,
        "selected_experiment_id": ranked[0]["experiment_id"] if ranked else None,
        "model_assumptions": [
            "Hypotheses are mutually exclusive and collectively exhaustive for this calculation.",
            "Caller-supplied priors and likelihoods are treated as inputs, not independently validated facts.",
            "Expected information gain is conditional on the supplied probability model.",
        ],
        "experiment_executed": False,
        "measurement_validated": False,
        "causal_effect_established": False,
        "scientific_truth_established": False,
    }

def analyze_experiment_sensitivity(
    scenarios: Sequence[Mapping[str, Any]],
    candidates: Sequence[ExperimentCandidate],
    *,
    cost_weight: float = 0.0,
    risk_weight: float = 0.0,
    max_cost: float = math.inf,
    max_risk: float = 1.0,
) -> dict[str, Any]:
    """Re-rank experiments across caller-declared prior/likelihood scenarios.

    Each scenario contains a unique scenario_id and a normalized priors mapping.
    Optional likelihoods maps experiment_id -> hypothesis_id -> outcome -> probability.
    Scenarios are sensitivity cases, not random samples or confidence intervals.
    """
    if not isinstance(scenarios, Sequence) or not scenarios:
        raise ValueError("scenarios must be a non-empty sequence")
    if not isinstance(candidates, Sequence) or not candidates:
        raise ValueError("candidates must be a non-empty sequence")
    candidate_ids = [item.experiment_id for item in candidates
                     if isinstance(item, ExperimentCandidate)]
    if len(candidate_ids) != len(candidates):
        raise TypeError("candidates must contain ExperimentCandidate values")
    if len(candidate_ids) != len(set(candidate_ids)):
        raise ValueError("experiment IDs must be unique")

    scenario_ids = set()
    results = []
    for scenario in scenarios:
        if not isinstance(scenario, Mapping):
            raise TypeError("each scenario must be a mapping")
        scenario_id = scenario.get("scenario_id")
        priors = scenario.get("priors")
        overrides = scenario.get("likelihoods", {})
        if not isinstance(scenario_id, str) or not scenario_id.strip() or scenario_id in scenario_ids:
            raise ValueError("scenario_id values must be unique non-empty strings")
        scenario_ids.add(scenario_id)
        if not isinstance(overrides, Mapping):
            raise ValueError(f"{scenario_id}: likelihoods must be a mapping")
        unknown = set(overrides) - set(candidate_ids)
        if unknown:
            raise ValueError(f"{scenario_id}: likelihood overrides reference unknown experiments: {sorted(unknown)}")
        scenario_candidates = [
            replace(candidate, likelihoods=overrides.get(candidate.experiment_id, candidate.likelihoods))
            for candidate in candidates
        ]
        ranked = rank_experiments(
            priors, scenario_candidates,
            cost_weight=cost_weight, risk_weight=risk_weight,
            max_cost=max_cost, max_risk=max_risk,
        )
        results.append({
            "scenario_id": scenario_id,
            "selected_experiment_id": ranked["selected_experiment_id"],
            "recommendations": ranked["recommendations"],
            "rejected": ranked["rejected"],
        })

    rank_positions: dict[str, list[int]] = {item: [] for item in candidate_ids}
    information_gains: dict[str, list[float]] = {item: [] for item in candidate_ids}
    winner_counts = {item: 0 for item in candidate_ids}
    for result in results:
        for position, recommendation in enumerate(result["recommendations"], start=1):
            experiment_id = recommendation["experiment_id"]
            rank_positions[experiment_id].append(position)
            information_gains[experiment_id].append(
                recommendation["expected_information_gain_bits"]
            )
        if result["selected_experiment_id"] is not None:
            winner_counts[result["selected_experiment_id"]] += 1

    summary = {}
    for experiment_id in candidate_ids:
        ranks = rank_positions[experiment_id]
        gains = information_gains[experiment_id]
        summary[experiment_id] = {
            "recommendation_frequency": len(ranks) / len(results),
            "selection_frequency": winner_counts[experiment_id] / len(results),
            "mean_rank_when_feasible": sum(ranks) / len(ranks) if ranks else None,
            "expected_information_gain_range_bits": (
                {"minimum": min(gains), "maximum": max(gains)} if gains else None
            ),
            "feasible_scenario_count": len(ranks),
        }
    return {
        "schema": "imia.active-learning-sensitivity.v1",
        "scenario_count": len(results),
        "scenarios": results,
        "summary": summary,
        "interpretation": (
            "Sensitivity across declared scenarios only; not a probability distribution, "
            "confidence interval, or guarantee of realized information gain."
        ),
        "experiment_executed": False,
        "scientific_truth_established": False,
    }

