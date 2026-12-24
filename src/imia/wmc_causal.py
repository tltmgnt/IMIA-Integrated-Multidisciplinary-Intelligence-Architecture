"""WMC-03 causal-identification evaluator for controlled intervention trials.

The evaluator estimates treatment effects from unit-level trial records. It is
not a learned causal world model and does not identify effects without the
stated design/assumption contract. Potential outcomes are accepted only as an
explicit simulation oracle for benchmark evaluation.
"""
from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any


class CausalEvaluationError(ValueError):
    """Raised when a causal trial violates its declared data/design contract."""


def _finite_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CausalEvaluationError(f"{field} must be a finite number")
    result = float(value)
    if not math.isfinite(result):
        raise CausalEvaluationError(f"{field} must be a finite number")
    return result


def _mean(values: Sequence[float]) -> float:
    if not values:
        raise CausalEvaluationError("cannot calculate a mean from an empty group")
    return sum(values) / len(values)


def _validate_records(
    records: Sequence[Mapping[str, Any]], assignment_design: str
) -> list[dict[str, Any]]:
    if (
        not isinstance(records, Sequence)
        or isinstance(records, (str, bytes))
        or not records
    ):
        raise CausalEvaluationError("records must be a non-empty sequence")
    if assignment_design not in {"randomized", "observational"}:
        raise CausalEvaluationError(
            "assignment_design must be 'randomized' or 'observational'"
        )

    normalized = []
    seen_ids = set()
    oracle_presence = []
    prediction_presence = []
    for index, record in enumerate(records):
        if not isinstance(record, Mapping):
            raise CausalEvaluationError(f"records[{index}] must be a mapping")
        unit_id = record.get("unit_id")
        if not isinstance(unit_id, str) or not unit_id.strip():
            raise CausalEvaluationError(f"records[{index}].unit_id must be a non-empty string")
        if unit_id in seen_ids:
            raise CausalEvaluationError(f"duplicate unit_id: {unit_id}")
        seen_ids.add(unit_id)

        treatment = record.get("treatment")
        if isinstance(treatment, bool) or not isinstance(treatment, int) or treatment not in (0, 1):
            raise CausalEvaluationError(f"records[{index}].treatment must be binary 0 or 1")
        row = {
            "unit_id": unit_id,
            "treatment": int(treatment),
            "outcome": _finite_number(record.get("outcome"), f"records[{index}].outcome"),
            "stratum": record.get("confounder_stratum"),
        }
        if assignment_design == "observational":
            try:
                hash(row["stratum"])
            except TypeError as exc:
                raise CausalEvaluationError(
                    f"records[{index}].confounder_stratum must be hashable"
                ) from exc
        if assignment_design == "randomized":
            propensity = _finite_number(
                record.get("assignment_probability"),
                f"records[{index}].assignment_probability",
            )
            if not 0.0 < propensity < 1.0:
                raise CausalEvaluationError(
                    f"records[{index}].assignment_probability must be strictly between 0 and 1"
                )
            row["propensity"] = propensity
        elif row["stratum"] is None:
            raise CausalEvaluationError(
                f"records[{index}].confounder_stratum is required for observational adjustment"
            )

        has_oracle = "potential_outcome_0" in record or "potential_outcome_1" in record
        if has_oracle:
            if not {"potential_outcome_0", "potential_outcome_1"}.issubset(record):
                raise CausalEvaluationError(
                    f"records[{index}] must supply both potential outcomes or neither"
                )
            row["potential_outcome_0"] = _finite_number(
                record["potential_outcome_0"], f"records[{index}].potential_outcome_0"
            )
            row["potential_outcome_1"] = _finite_number(
                record["potential_outcome_1"], f"records[{index}].potential_outcome_1"
            )
            factual = row[f"potential_outcome_{row['treatment']}"]
            if not math.isclose(row["outcome"], factual, rel_tol=1e-9, abs_tol=1e-9):
                raise CausalEvaluationError(
                    f"records[{index}] outcome violates consistency with its assigned potential outcome"
                )
        oracle_presence.append(has_oracle)

        has_prediction = "predicted_potential_outcome_0" in record or (
            "predicted_potential_outcome_1" in record
        )
        if has_prediction:
            if not {"predicted_potential_outcome_0", "predicted_potential_outcome_1"}.issubset(
                record
            ):
                raise CausalEvaluationError(
                    f"records[{index}] must supply both predicted potential outcomes or neither"
                )
            row["predicted_potential_outcome_0"] = _finite_number(
                record["predicted_potential_outcome_0"],
                f"records[{index}].predicted_potential_outcome_0",
            )
            row["predicted_potential_outcome_1"] = _finite_number(
                record["predicted_potential_outcome_1"],
                f"records[{index}].predicted_potential_outcome_1",
            )
        prediction_presence.append(has_prediction)
        normalized.append(row)

    if len(set(oracle_presence)) != 1:
        raise CausalEvaluationError("potential-outcome oracle must be present for every record or none")
    if len(set(prediction_presence)) != 1:
        raise CausalEvaluationError("potential-outcome predictions must be present for every record or none")

    if not any(row["treatment"] == 0 for row in normalized) or not any(
        row["treatment"] == 1 for row in normalized
    ):
        raise CausalEvaluationError("both treatment arms must contain at least one unit")
    return normalized


def _stratified_effect(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    groups: dict[Any, dict[int, list[float]]] = defaultdict(lambda: {0: [], 1: []})
    for row in rows:
        groups[row["stratum"]][row["treatment"]].append(row["outcome"])
    missing = [
        str(stratum)
        for stratum, arms in groups.items()
        if not arms[0] or not arms[1]
    ]
    if missing:
        raise CausalEvaluationError(
            "confounder-stratum positivity/overlap failed; both arms are required in "
            + ", ".join(sorted(missing))
        )
    total = len(rows)
    components = []
    estimate = 0.0
    for stratum, arms in sorted(groups.items(), key=lambda item: str(item[0])):
        weight = (len(arms[0]) + len(arms[1])) / total
        difference = _mean(arms[1]) - _mean(arms[0])
        estimate += weight * difference
        components.append({
            "stratum": str(stratum),
            "weight": weight,
            "control_count": len(arms[0]),
            "treated_count": len(arms[1]),
            "within_stratum_effect": difference,
        })
    return {"estimate": estimate, "strata": components}


def evaluate_wmc03_trial(
    records: Sequence[Mapping[str, Any]], *, assignment_design: str
) -> dict[str, Any]:
    """Evaluate a binary intervention trial with explicit identification assumptions.

    For randomized trials, assignment probabilities are supplied per unit and
    a Horvitz-Thompson ATE estimate is reported. For observational records,
    standardized within-stratum differences are reported and require overlap
    in every represented confounder stratum. Oracle potential outcomes and
    predictions are optional and intended for synthetic benchmark datasets only.
    """
    rows = _validate_records(records, assignment_design)
    treated = [row["outcome"] for row in rows if row["treatment"] == 1]
    control = [row["outcome"] for row in rows if row["treatment"] == 0]
    naive_difference = _mean(treated) - _mean(control)

    result: dict[str, Any] = {
        "schema": "imia.wmc03-causal-trial-evaluation/1.0",
        "assignment_design": assignment_design,
        "sample_count": len(rows),
        "treatment_counts": {"control": len(control), "treated": len(treated)},
        "naive_difference_in_means": naive_difference,
        "identification_status": "ASSUMPTION_CONDITIONAL_ESTIMATE",
        "assumptions": [
            "Consistency: observed outcome equals the potential outcome under assigned treatment.",
            "No interference between units (SUTVA component).",
            "Positivity: both treatment states are represented in the target population/strata.",
            (
                "Random assignment is implemented as declared and supplied assignment "
                "probabilities are correct."
                if assignment_design == "randomized"
                else "Conditional exchangeability holds within the supplied confounder strata."
            ),
        ],
        "diagnostics": {
            "unique_unit_ids": True,
            "both_treatment_arms_present": True,
            "finite_observed_outcomes": True,
        },
        "scientific_claim": False,
        "researchos_submission_status": "NOT_SUBMITTED",
    }

    if assignment_design == "randomized":
        estimate = _mean([
            row["treatment"] * row["outcome"] / row["propensity"]
            - (1 - row["treatment"]) * row["outcome"] / (1 - row["propensity"])
            for row in rows
        ])
        result["primary_ate_estimator"] = "HORVITZ_THOMPSON"
        result["ate_estimate"] = estimate
        result["propensity_diagnostics"] = {
            "minimum": min(row["propensity"] for row in rows),
            "maximum": max(row["propensity"] for row in rows),
        }
    else:
        adjusted = _stratified_effect(rows)
        result["primary_ate_estimator"] = "STRATIFIED_STANDARDIZATION"
        result["ate_estimate"] = adjusted["estimate"]
        result["stratified_adjustment"] = adjusted

    if "potential_outcome_0" in rows[0]:
        oracle_effects = [
            row["potential_outcome_1"] - row["potential_outcome_0"] for row in rows
        ]
        oracle_ate = _mean(oracle_effects)
        result["simulation_oracle"] = {
            "finite_sample_ate": oracle_ate,
            "estimation_error": result["ate_estimate"] - oracle_ate,
            "oracle_is_observed_data": False,
            "interpretation": (
                "Known potential outcomes are simulation ground truth, not available "
                "for ordinary real-world units."
            ),
        }
        if "predicted_potential_outcome_0" in rows[0]:
            predicted_effects = [
                row["predicted_potential_outcome_1"]
                - row["predicted_potential_outcome_0"]
                for row in rows
            ]
            result["counterfactual_prediction"] = {
                "mean_absolute_error": _mean([
                    abs(row[f"predicted_potential_outcome_{arm}"]
                        - row[f"potential_outcome_{arm}"])
                    for row in rows for arm in (0, 1)
                ]),
                "individual_treatment_effect_mae": _mean([
                    abs(predicted - actual)
                    for predicted, actual in zip(predicted_effects, oracle_effects)
                ]),
                "oracle_scope": "synthetic benchmark only; both potential outcomes are not jointly observable in real trials",
            }
    elif "predicted_potential_outcome_0" in rows[0]:
        raise CausalEvaluationError(
            "counterfactual prediction scoring requires synthetic potential-outcome oracle values"
        )

    return result
