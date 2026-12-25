"""Uncertainty summaries for paired held-out active-learning comparisons.

The bootstrap interval and sign test are descriptive inferential tools under
explicit sampling assumptions. They do not authenticate case independence or
establish population-level performance.
"""
from __future__ import annotations

import math
import random
from collections.abc import Sequence
from typing import Any

SCHEMA = "imia.paired-evaluation-uncertainty.v1"


def _quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] + fraction * (ordered[upper] - ordered[lower])


def _exact_two_sided_sign_p_value(positive: int, negative: int) -> float | None:
    non_ties = positive + negative
    if non_ties == 0:
        return None
    tail = min(positive, negative)
    probability = sum(math.comb(non_ties, k) for k in range(tail + 1)) / (2**non_ties)
    return min(1.0, 2.0 * probability)


def summarize_paired_deltas(
    deltas: Sequence[float],
    *,
    confidence_level: float = 0.95,
    resamples: int = 10_000,
    seed: int = 20261225,
) -> dict[str, Any]:
    """Summarize active-minus-baseline paired case deltas in information bits.

    Percentile bootstrap resamples whole paired case deltas with replacement.
    The exact two-sided sign test excludes ties. Both procedures treat supplied
    cases as the sampling units; the function cannot verify independence,
    representativeness, preregistration, or absence of selection leakage.
    """
    if not isinstance(deltas, Sequence) or isinstance(deltas, (str, bytes)) or len(deltas) < 2:
        raise ValueError("deltas must contain at least two paired numeric values")
    values: list[float] = []
    for value in deltas:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError("each paired delta must be a finite number")
        values.append(float(value))
    if isinstance(confidence_level, bool) or not isinstance(confidence_level, (int, float)) or not math.isfinite(confidence_level) or not 0 < confidence_level < 1:
        raise ValueError("confidence_level must be finite and strictly between 0 and 1")
    if isinstance(resamples, bool) or not isinstance(resamples, int) or resamples < 100:
        raise ValueError("resamples must be an integer >= 100")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")

    rng = random.Random(seed)
    n = len(values)
    bootstrap_means = [
        sum(rng.choices(values, k=n)) / n
        for _ in range(resamples)
    ]
    alpha = 1.0 - float(confidence_level)
    positive = sum(value > 0 for value in values)
    negative = sum(value < 0 for value in values)
    ties = n - positive - negative
    return {
        "schema": SCHEMA,
        "case_count": n,
        "mean_paired_delta_bits": sum(values) / n,
        "median_paired_delta_bits": _quantile(values, 0.5),
        "minimum_paired_delta_bits": min(values),
        "maximum_paired_delta_bits": max(values),
        "positive_case_count": positive,
        "tie_case_count": ties,
        "negative_case_count": negative,
        "exact_two_sided_sign_test_p_value": _exact_two_sided_sign_p_value(positive, negative),
        "bootstrap": {
            "method": "paired_case_percentile_bootstrap",
            "resamples": resamples,
            "seed": seed,
            "confidence_level": float(confidence_level),
            "lower_percentile": alpha / 2,
            "upper_percentile": 1 - alpha / 2,
            "mean_delta_interval_bits": [
                _quantile(bootstrap_means, alpha / 2),
                _quantile(bootstrap_means, 1 - alpha / 2),
            ],
            "interpretation": "Percentile interval conditional on supplied paired cases and exchangeable independent case sampling; not a guarantee of calibration.",
        },
        "assumptions_verified": False,
        "multiple_comparison_adjustment": "none",
        "scientific_truth_established": False,
    }
