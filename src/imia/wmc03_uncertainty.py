"""Uncertainty and randomization-inference diagnostics for WMC-03.

This module independently recomputes the Bernoulli-assignment Horvitz-Thompson
estimate from unit-level records. It reports a design-based variance estimate,
a clearly labelled Wald interval, and a Fisher sharp-null randomization test.
It does not solve interference, noncompliance, missing outcomes, or design
mis-specification.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
import random
from collections.abc import Mapping, Sequence
from typing import Any

from imia.wmc_causal import CausalEvaluationError, _finite_number, evaluate_wmc03_trial

SCHEMA = "imia.wmc03-causal-uncertainty/1.0"
Z_975 = 1.959963984540054


def _validate_randomized_records(
    records: Sequence[Mapping[str, Any]],
) -> list[tuple[int, float, float]]:
    if not isinstance(records, Sequence) or isinstance(records, (str, bytes)) or not records:
        raise CausalEvaluationError("records must be a non-empty sequence")
    normalized: list[tuple[int, float, float]] = []
    ids: set[str] = set()
    for index, record in enumerate(records):
        if not isinstance(record, Mapping):
            raise CausalEvaluationError(f"records[{index}] must be a mapping")
        unit_id = record.get("unit_id")
        if not isinstance(unit_id, str) or not unit_id.strip() or unit_id in ids:
            raise CausalEvaluationError(f"records[{index}] has missing or duplicate unit_id")
        ids.add(unit_id)
        treatment = record.get("treatment")
        if isinstance(treatment, bool) or not isinstance(treatment, int) or treatment not in (0, 1):
            raise CausalEvaluationError(f"records[{index}].treatment must be binary 0 or 1")
        outcome = _finite_number(record.get("outcome"), f"records[{index}].outcome")
        propensity = _finite_number(
            record.get("assignment_probability"),
            f"records[{index}].assignment_probability",
        )
        if not 0.0 < propensity < 1.0:
            raise CausalEvaluationError(
                f"records[{index}].assignment_probability must be strictly between 0 and 1"
            )
        normalized.append((treatment, outcome, propensity))
    if not any(z == 1 for z, _, _ in normalized) or not any(z == 0 for z, _, _ in normalized):
        raise CausalEvaluationError("both treatment arms must be represented")
    return normalized


def _ht_statistic(assignments: Sequence[int], outcomes: Sequence[float],
                  propensities: Sequence[float]) -> float:
    n = len(assignments)
    return sum(
        z * y / p - (1 - z) * y / (1 - p)
        for z, y, p in zip(assignments, outcomes, propensities)
    ) / n


def evaluate_wmc03_uncertainty(
    records: Sequence[Mapping[str, Any]],
    *,
    exact_enumeration_limit: int = 18,
    monte_carlo_draws: int = 20_000,
    seed: int = 20261224,
) -> dict[str, Any]:
    """Return uncertainty diagnostics under independent Bernoulli assignment.

    The randomization test is Fisher's sharp-null test. Exact enumeration is
    used through exact_enumeration_limit units; otherwise a seeded Monte Carlo
    test with the +1 correction is used. The normal interval is approximate.
    """
    if not 1 <= exact_enumeration_limit <= 18 or monte_carlo_draws < 1:
        raise CausalEvaluationError("exact_enumeration_limit must be in [1, 18] and Monte Carlo draws positive")
    rows = _validate_randomized_records(records)
    assignments = [row[0] for row in rows]
    outcomes = [row[1] for row in rows]
    propensities = [row[2] for row in rows]
    n = len(rows)
    estimate = _ht_statistic(assignments, outcomes, propensities)

    # Unbiased estimator of a conservative variance bound. The unobserved
    # cross-potential-outcome term is bounded using (Y1 - Y0)^2 >= 0.
    variance = sum(
        z * (y / p) ** 2 + (1 - z) * (y / (1.0 - p)) ** 2
        for z, y, p in rows
    ) / (n * n)
    standard_error = math.sqrt(max(variance, 0.0))
    interval = [
        estimate - Z_975 * standard_error,
        estimate + Z_975 * standard_error,
    ]

    observed_abs = abs(estimate)
    tolerance = 1e-12
    if n <= exact_enumeration_limit:
        total_probability = 0.0
        extreme_probability = 0.0
        assignment_count = 0
        for candidate in itertools.product((0, 1), repeat=n):
            probability = math.prod(
                p if z else 1.0 - p
                for z, p in zip(candidate, propensities)
            )
            total_probability += probability
            candidate_stat = _ht_statistic(candidate, outcomes, propensities)
            if abs(candidate_stat) + tolerance >= observed_abs:
                extreme_probability += probability
            assignment_count += 1
        p_value = min(1.0, extreme_probability / total_probability)
        test_method = "EXACT_FISHER_SHARP_NULL_INDEPENDENT_BERNOULLI"
        draws = assignment_count
    else:
        rng = random.Random(seed)
        extreme = 0
        for _ in range(monte_carlo_draws):
            candidate = [
                1 if rng.random() < p else 0 for p in propensities
            ]
            candidate_stat = _ht_statistic(candidate, outcomes, propensities)
            if abs(candidate_stat) + tolerance >= observed_abs:
                extreme += 1
        p_value = (extreme + 1) / (monte_carlo_draws + 1)
        test_method = "MONTE_CARLO_FISHER_SHARP_NULL_INDEPENDENT_BERNOULLI"
        draws = monte_carlo_draws

    return {
        "schema": SCHEMA,
        "estimand": "FINITE_SAMPLE_ATE",
        "estimator": "HORVITZ_THOMPSON",
        "estimate_recomputed": estimate,
        "variance_estimator": "UNBIASED_ESTIMATOR_OF_CONSERVATIVE_DESIGN_VARIANCE_BOUND",
        "estimated_variance": variance,
        "standard_error": standard_error,
        "standard_error_interpretation": "CONSERVATIVE_BOUND_UNDER_DECLARED_BERNOULLI_DESIGN",
        "confidence_interval": {
            "level": 0.95,
            "method": "NORMAL_WALD_APPROXIMATION",
            "lower": interval[0],
            "upper": interval[1],
        },
        "randomization_inference": {
            "null": "FISHER_SHARP_NULL_OF_ZERO_EFFECT_FOR_EVERY_UNIT",
            "method": test_method,
            "two_sided_p_value": p_value,
            "assignments_evaluated": draws,
            "monte_carlo_seed": seed if n > exact_enumeration_limit else None,
            "monte_carlo_draws": monte_carlo_draws if n > exact_enumeration_limit else None,
        },
        "assignment_model": "INDEPENDENT_BERNOULLI_WITH_KNOWN_UNIT_PROBABILITIES",
        "n_units": n,
        "exact_enumeration_limit": exact_enumeration_limit,
        "interpretation": "DESIGN_CONDITIONAL; WALD_INTERVAL_IS_APPROXIMATE",
        "limitations": [
            "The assignment mechanism and supplied probabilities are assumed correct, not authenticated.",
            "The Wald interval is an approximation and can be poor in small samples or with extreme propensities.",
            "The Fisher test addresses the sharp null, not the null of zero average treatment effect.",
            "The analysis assumes independent Bernoulli assignment; blocked, clustered, paired, or fixed-count randomization requires a matching assignment generator.",
            "The estimator is intention-to-treat only when treatment denotes randomized assignment.",
            "No adjustment is made for interference, noncompliance, missing outcomes, attrition, or post-treatment selection.",
        ],
        "scientific_claim": False,
        "independent_reproduction_status": "NOT_PERFORMED",
    }



def evaluate_wmc03_with_uncertainty(
    records: Sequence[Mapping[str, Any]],
    *,
    exact_enumeration_limit: int = 18,
    monte_carlo_draws: int = 20_000,
    seed: int = 20261224,
    agreement_tolerance: float = 1e-10,
) -> dict[str, Any]:
    """Combine the primary WMC-03 evaluator with a separate uncertainty routine.

    The second calculation is an internal implementation cross-check, not
    external independent reproduction. The raw input receives a canonical
    SHA-256 fingerprint for audit correlation.
    """
    primary = evaluate_wmc03_trial(records, assignment_design="randomized")
    uncertainty = evaluate_wmc03_uncertainty(
        records,
        exact_enumeration_limit=exact_enumeration_limit,
        monte_carlo_draws=monte_carlo_draws,
        seed=seed,
    )
    difference = abs(
        float(primary["ate_estimate"]) - float(uncertainty["estimate_recomputed"])
    )
    if difference > agreement_tolerance:
        raise CausalEvaluationError(
            "primary and uncertainty estimator calculations disagree"
        )
    canonical = json.dumps(
        list(records), sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return {
        **primary,
        "uncertainty": uncertainty,
        "internal_estimator_cross_check": {
            "status": "MATCH",
            "absolute_difference": difference,
            "tolerance": agreement_tolerance,
            "independent_reproduction": False,
        },
        "trial_records_sha256": hashlib.sha256(canonical).hexdigest(),
        "researchos_submission_status": "NOT_SUBMITTED",
    }
