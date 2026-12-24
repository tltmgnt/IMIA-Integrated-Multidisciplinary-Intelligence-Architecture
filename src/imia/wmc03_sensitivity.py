"""Transparent bounded sensitivity analysis for one omitted binary confounder.

This is a partial-identification diagnostic, not an estimator of the confounder
or a universal sensitivity analysis. The user supplies explicit bounds on the
confounder's outcome effect and prevalence imbalance between treatment arms.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any


class SensitivityAnalysisError(ValueError):
    """Raised when the stated sensitivity bounds are invalid."""


def evaluate_binary_confounder_sensitivity(
    adjusted_effect: float,
    *,
    max_outcome_effect: float,
    max_prevalence_imbalance: float,
    prevalence_grid: Sequence[float] | None = None,
) -> dict[str, Any]:
    """Bound omitted-variable bias by |effect_U| * |prevalence_gap_U|.

    Assumes one binary omitted confounder U, an additive outcome effect bounded
    by max_outcome_effect, and a treatment-control prevalence gap bounded by
    max_prevalence_imbalance. No values are inferred from observed data.

    When no grid is supplied, construct a five-point grid within the declared
    prevalence-imbalance bound, including both endpoints.
    """
    values = {
        "adjusted_effect": adjusted_effect,
        "max_outcome_effect": max_outcome_effect,
        "max_prevalence_imbalance": max_prevalence_imbalance,
    }
    for name, value in values.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise SensitivityAnalysisError(f"{name} must be finite numeric")
    if max_outcome_effect < 0:
        raise SensitivityAnalysisError("max_outcome_effect must be non-negative")
    if not 0.0 <= max_prevalence_imbalance <= 1.0:
        raise SensitivityAnalysisError("max_prevalence_imbalance must be in [0, 1]")
    if prevalence_grid is None:
        prevalence_grid = tuple(
            max_prevalence_imbalance * fraction
            for fraction in (0.0, 0.25, 0.5, 0.75, 1.0)
        )
    if not isinstance(prevalence_grid, Sequence) or isinstance(prevalence_grid, (str, bytes)):
        raise SensitivityAnalysisError("prevalence_grid must be a sequence")
    grid = []
    for gap in prevalence_grid:
        if isinstance(gap, bool) or not isinstance(gap, (int, float)) or not math.isfinite(gap):
            raise SensitivityAnalysisError("prevalence_grid values must be finite numeric")
        if not 0.0 <= gap <= max_prevalence_imbalance:
            raise SensitivityAnalysisError("prevalence_grid values must be within declared bound")
        bias = max_outcome_effect * gap
        grid.append({
            "prevalence_imbalance": float(gap),
            "maximum_absolute_bias": bias,
            "lower_effect_bound": adjusted_effect - bias,
            "upper_effect_bound": adjusted_effect + bias,
            "sign_robust": (
                adjusted_effect - bias > 0
                if adjusted_effect > 0
                else adjusted_effect + bias < 0
                if adjusted_effect < 0
                else False
            ),
        })
    total_bias = max_outcome_effect * max_prevalence_imbalance
    tipping_gap = (
        abs(adjusted_effect) / max_outcome_effect
        if max_outcome_effect > 0 else None
    )
    return {
        "schema": "imia.wmc03-binary-confounder-sensitivity/1.0",
        "method": "ADDITIVE_BIAS_BOUND_ONE_BINARY_OMITTED_CONFOUNDER",
        "adjusted_effect": float(adjusted_effect),
        "declared_max_outcome_effect": float(max_outcome_effect),
        "declared_max_prevalence_imbalance": float(max_prevalence_imbalance),
        "maximum_absolute_bias": total_bias,
        "worst_case_effect_interval": [
            adjusted_effect - total_bias,
            adjusted_effect + total_bias,
        ],
        "sign_robust_under_declared_bound": (
            adjusted_effect - total_bias > 0
            if adjusted_effect > 0
            else adjusted_effect + total_bias < 0
            if adjusted_effect < 0
            else False
        ),
        "prevalence_imbalance_tipping_point": tipping_gap,
        "grid": grid,
        "assumptions": [
            "Exactly one omitted binary confounder is represented by the sensitivity model.",
            "Its additive outcome effect is bounded by the user-supplied maximum.",
            "Its treatment-control prevalence imbalance is bounded by the user-supplied maximum.",
            "The adjusted effect is otherwise valid under the observed-confounder identification model.",
        ],
        "bounds_are_user_supplied_not_estimated": True,
        "scientific_claim": False,
    }
