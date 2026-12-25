"""Held-out evaluation of active-learning recommendations.

The evaluator compares predicted expected information gain with the realized
posterior-entropy change on caller-supplied held-out cases. It is an evaluation
harness, not a source of independently verified outcomes or scientific truth.
"""
from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

from imia.active_learning import ExperimentCandidate, rank_experiments

SCHEMA = "imia.active-learning-held-out-evaluation.v1"


def _entropy(probabilities: Sequence[float]) -> float:
    return -sum(float(p) * math.log2(float(p)) for p in probabilities if p > 0)


def _validate_distribution(distribution: Mapping[str, Any], *, field: str) -> None:
    if not isinstance(distribution, Mapping) or not distribution:
        raise ValueError(f"{field} must be a non-empty probability mapping")
    values = list(distribution.values())
    if any(isinstance(value, bool) or not isinstance(value, (int, float))
           or not math.isfinite(value) or value < 0 or value > 1 for value in values):
        raise ValueError(f"{field} probabilities must be finite and in [0, 1]")
    if not math.isclose(sum(values), 1.0, rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError(f"{field} probabilities must sum to 1")


def _realized_information_gain(
    priors: Mapping[str, float],
    candidate: ExperimentCandidate,
    observed_outcome: str,
) -> dict[str, Any]:
    labels = set(next(iter(candidate.likelihoods.values())))
    if observed_outcome not in labels:
        raise ValueError(
            f"{candidate.experiment_id}: observed outcome {observed_outcome!r} "
            "is outside the declared outcome space"
        )
    prior_entropy = _entropy(list(priors.values()))
    predictive_probability = sum(
        float(priors[hypothesis]) * float(candidate.likelihoods[hypothesis][observed_outcome])
        for hypothesis in priors
    )
    if predictive_probability <= 0:
        raise ValueError(
            f"{candidate.experiment_id}: observed outcome has zero predictive probability"
        )
    posterior = {
        hypothesis: (
            float(priors[hypothesis])
            * float(candidate.likelihoods[hypothesis][observed_outcome])
            / predictive_probability
        )
        for hypothesis in priors
    }
    posterior_entropy = _entropy(list(posterior.values()))
    # Pointwise realized information gain can be negative; do not clamp it.
    return {
        "observed_outcome": observed_outcome,
        "predictive_probability": predictive_probability,
        "posterior": posterior,
        "prior_entropy_bits": prior_entropy,
        "posterior_entropy_bits": posterior_entropy,
        "realized_information_gain_bits": prior_entropy - posterior_entropy,
    }


def evaluate_held_out_active_learning(
    *,
    training_case_ids: Sequence[str],
    held_out_cases: Sequence[Mapping[str, Any]],
    baselines: Mapping[str, str],
    cost_weight: float = 0.0,
    risk_weight: float = 0.0,
    max_cost: float = math.inf,
    max_risk: float = 1.0,
) -> dict[str, Any]:
    """Evaluate selected experiments on held-out cases against named baselines.

    Each case has case_id, stratum, priors, candidates (ExperimentCandidate
    sequence), and observed_outcomes mapping experiment_id -> outcome label.
    Baselines map a stable baseline name to an experiment_id present in each case.
    """
    if not isinstance(training_case_ids, Sequence) or isinstance(training_case_ids, (str, bytes)):
        raise TypeError("training_case_ids must be a sequence of IDs")
    if any(not isinstance(item, str) or not item.strip() for item in training_case_ids):
        raise ValueError("training case IDs must be non-empty strings")
    if len(training_case_ids) != len(set(training_case_ids)):
        raise ValueError("training case IDs must be unique")
    if not isinstance(held_out_cases, Sequence) or isinstance(held_out_cases, (str, bytes)) or not held_out_cases:
        raise ValueError("held_out_cases must be a non-empty sequence")
    if not isinstance(baselines, Mapping) or not baselines:
        raise ValueError("at least one named baseline is required")
    if any(not isinstance(name, str) or not name.strip()
           or not isinstance(experiment_id, str) or not experiment_id.strip()
           for name, experiment_id in baselines.items()):
        raise ValueError("baseline names and experiment IDs must be non-empty strings")

    training_ids = set(training_case_ids)
    case_ids: set[str] = set()
    rows: list[dict[str, Any]] = []
    for case in held_out_cases:
        if not isinstance(case, Mapping):
            raise TypeError("each held-out case must be a mapping")
        case_id = case.get("case_id")
        stratum = case.get("stratum", "UNSTRATIFIED")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in case_ids:
            raise ValueError("held-out case IDs must be unique non-empty strings")
        if case_id in training_ids:
            raise ValueError(f"held-out case {case_id!r} overlaps training_case_ids")
        if not isinstance(stratum, str) or not stratum.strip():
            raise ValueError(f"{case_id}: stratum must be a non-empty string")
        case_ids.add(case_id)

        priors = case.get("priors")
        _validate_distribution(priors, field=f"{case_id}.priors")
        if any(not isinstance(hypothesis, str) or not hypothesis.strip() for hypothesis in priors):
            raise ValueError(f"{case_id}: hypothesis IDs must be non-empty strings")
        candidates = case.get("candidates")
        if not isinstance(candidates, Sequence) or isinstance(candidates, (str, bytes)) or not candidates:
            raise ValueError(f"{case_id}: candidates must be a non-empty sequence")
        if any(not isinstance(candidate, ExperimentCandidate) for candidate in candidates):
            raise TypeError(f"{case_id}: candidates must be ExperimentCandidate values")
        candidate_by_id = {candidate.experiment_id: candidate for candidate in candidates}
        if len(candidate_by_id) != len(candidates):
            raise ValueError(f"{case_id}: experiment IDs must be unique")
        observed = case.get("observed_outcomes")
        if not isinstance(observed, Mapping):
            raise ValueError(f"{case_id}: observed_outcomes must be a mapping")
        if set(observed) != set(candidate_by_id):
            raise ValueError(f"{case_id}: observed_outcomes must cover exactly the candidate IDs")

        ranked = rank_experiments(
            priors, candidates, cost_weight=cost_weight, risk_weight=risk_weight,
            max_cost=max_cost, max_risk=max_risk,
        )
        selected_id = ranked["selected_experiment_id"]
        if selected_id is None:
            raise ValueError(f"{case_id}: no feasible active-learning recommendation")
        methods = {"active_learning": selected_id, **dict(baselines)}
        case_rows = {}
        for method, experiment_id in methods.items():
            if experiment_id not in candidate_by_id:
                raise ValueError(f"{case_id}: {method} references unknown experiment {experiment_id!r}")
            recommendation = next(
                (item for item in ranked["recommendations"] if item["experiment_id"] == experiment_id),
                None,
            )
            if recommendation is None:
                raise ValueError(f"{case_id}: {method} selected an infeasible or filtered experiment")
            realized = _realized_information_gain(priors, candidate_by_id[experiment_id], observed[experiment_id])
            case_rows[method] = {
                "experiment_id": experiment_id,
                "expected_information_gain_bits": recommendation["expected_information_gain_bits"],
                **realized,
                "prediction_error_bits": (
                    realized["realized_information_gain_bits"]
                    - recommendation["expected_information_gain_bits"]
                ),
            }
        rows.append({"case_id": case_id, "stratum": stratum, "methods": case_rows})

    method_names = ["active_learning", *baselines.keys()]
    by_method: dict[str, list[float]] = defaultdict(list)
    expected_by_method: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        for method, result in row["methods"].items():
            by_method[method].append(result["realized_information_gain_bits"])
            expected_by_method[method].append(result["expected_information_gain_bits"])

    summary = {}
    for method in method_names:
        realized = by_method[method]
        expected = expected_by_method[method]
        summary[method] = {
            "case_count": len(realized),
            "mean_expected_information_gain_bits": sum(expected) / len(expected),
            "mean_realized_information_gain_bits": sum(realized) / len(realized),
            "mean_prediction_error_bits": (
                sum(actual - prediction for actual, prediction in zip(realized, expected))
                / len(realized)
            ),
            "minimum_realized_information_gain_bits": min(realized),
            "maximum_realized_information_gain_bits": max(realized),
        }

    active_values = by_method["active_learning"]
    paired = {}
    for baseline in baselines:
        differences = [
            row["methods"]["active_learning"]["realized_information_gain_bits"]
            - row["methods"][baseline]["realized_information_gain_bits"]
            for row in rows
        ]
        paired[baseline] = {
            "mean_paired_realized_gain_delta_bits": sum(differences) / len(differences),
            "positive_case_fraction": sum(delta > 0 for delta in differences) / len(differences),
            "tie_case_fraction": sum(delta == 0 for delta in differences) / len(differences),
            "negative_case_fraction": sum(delta < 0 for delta in differences) / len(differences),
            "case_count": len(differences),
        }

    stratified: dict[str, dict[str, Any]] = {}
    strata = sorted({row["stratum"] for row in rows})
    for stratum in strata:
        subset = [row for row in rows if row["stratum"] == stratum]
        stratified[stratum] = {
            method: {
                "case_count": len(subset),
                "mean_realized_information_gain_bits": sum(
                    row["methods"][method]["realized_information_gain_bits"] for row in subset
                ) / len(subset),
            }
            for method in method_names
        }

    return {
        "schema": SCHEMA,
        "training_case_count": len(training_ids),
        "held_out_case_count": len(rows),
        "held_out_case_ids": [row["case_id"] for row in rows],
        "method_summary": summary,
        "paired_baseline_comparisons": paired,
        "stratified_summary": stratified,
        "cases": rows,
        "interpretation": (
            "Realized information gain is the pointwise prior-to-posterior entropy change "
            "for the observed outcome and can be negative. Results are conditional on "
            "caller-supplied priors, likelihoods and outcomes; no measurement authenticity, "
            "causal effect, statistical generalization or scientific truth is established."
        ),
        "experiment_executed_by_evaluator": False,
        "scientific_truth_established": False,
    }
