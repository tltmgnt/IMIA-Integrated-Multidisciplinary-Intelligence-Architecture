"""Fail-closed evaluator for preregistered randomized-intervention WMC-03 trials.

This module estimates an intention-to-treat contrast from assignment, not an
unqualified causal effect from observational correlation. Its strongest
interpretation is limited to a correctly randomized, faithfully executed,
well-defined intervention under the declared assumptions.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from typing import Any

REQUIRED_ASSUMPTIONS = {
    "random_assignment",
    "consistency",
    "positivity",
    "no_interference",
    "pre_treatment_covariates",
    "outcome_measurement_validity",
}
REQUIRED_PROTOCOL = {
    "protocol_id",
    "estimand",
    "assignment_mechanism",
    "treatment_label",
    "control_label",
    "outcome_name",
    "covariates",
    "randomization_unit",
    "assumptions",
    "negative_control_outcome",
}
SCHEMA = "imia.wmc03-randomized-intervention/1.0"


class CausalProtocolError(ValueError):
    """Raised when intervention data or identification conditions are incomplete."""


def _digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CausalProtocolError(f"{label} must be numeric")
    result = float(value)
    if not math.isfinite(result):
        raise CausalProtocolError(f"{label} must be finite")
    return result


def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values)


def _variance(values: Sequence[float]) -> float:
    center = _mean(values)
    return sum((value - center) ** 2 for value in values) / max(len(values) - 1, 1)


def _standardized_difference(treatment: Sequence[float], control: Sequence[float]) -> float:
    pooled = math.sqrt((_variance(treatment) + _variance(control)) / 2.0)
    difference = _mean(treatment) - _mean(control)
    return 0.0 if pooled == 0.0 and difference == 0.0 else (
        math.inf if pooled == 0.0 else difference / pooled
    )


def evaluate_wmc03(
    protocol: Mapping[str, Any],
    records: Sequence[Mapping[str, Any]],
    *,
    minimum_group_size: int = 2,
    minimum_fidelity: float = 0.95,
    maximum_absolute_smd: float = 0.25,
) -> dict[str, Any]:
    """Evaluate a randomized intervention trial and return an auditable ITT record.

    Each record requires unit_id, assignment, treatment_received, outcome,
    negative_control_outcome, intervention_fidelity, and every named covariate.
    Assignment is the analysis variable (ITT); received treatment is used only
    to report adherence. The function does not infer randomization from data.
    """
    if not isinstance(protocol, Mapping) or REQUIRED_PROTOCOL - set(protocol):
        missing = REQUIRED_PROTOCOL - set(protocol) if isinstance(protocol, Mapping) else REQUIRED_PROTOCOL
        raise CausalProtocolError(f"protocol missing fields: {', '.join(sorted(missing))}")
    if protocol["assignment_mechanism"] != "randomized":
        raise CausalProtocolError("WMC-03 v1 requires an explicitly randomized assignment mechanism")
    if protocol["estimand"] != "intention_to_treat":
        raise CausalProtocolError("WMC-03 v1 estimates intention_to_treat only")
    assumptions = protocol["assumptions"]
    if not isinstance(assumptions, Sequence) or isinstance(assumptions, (str, bytes)):
        raise CausalProtocolError("assumptions must be a sequence")
    missing_assumptions = REQUIRED_ASSUMPTIONS - set(assumptions)
    if missing_assumptions:
        raise CausalProtocolError(
            f"identification assumptions missing: {', '.join(sorted(missing_assumptions))}"
        )
    covariates = protocol["covariates"]
    if not isinstance(covariates, Sequence) or isinstance(covariates, (str, bytes)) or not covariates:
        raise CausalProtocolError("covariates must be a non-empty sequence of pre-treatment fields")
    if len(set(covariates)) != len(covariates) or any(not isinstance(x, str) or not x for x in covariates):
        raise CausalProtocolError("covariates must be unique non-empty field names")
    treatment_label = protocol["treatment_label"]
    control_label = protocol["control_label"]
    if treatment_label == control_label:
        raise CausalProtocolError("treatment and control labels must differ")
    if not isinstance(records, Sequence) or isinstance(records, (str, bytes)) or not records:
        raise CausalProtocolError("records must be a non-empty sequence")
    if minimum_group_size < 2 or not 0.0 < minimum_fidelity <= 1.0:
        raise CausalProtocolError("invalid minimum group size or fidelity threshold")
    if not 0.0 < maximum_absolute_smd < 1.0:
        raise CausalProtocolError("maximum_absolute_smd must be in (0, 1)")

    ids = []
    groups = {treatment_label: [], control_label: []}
    adherence = {treatment_label: [], control_label: []}
    fidelity = []
    covariate_values = {
        label: {name: [] for name in covariates}
        for label in (treatment_label, control_label)
    }
    negative_control = {treatment_label: [], control_label: []}
    for index, record in enumerate(records):
        required = {
            "unit_id", "assignment", "treatment_received", "outcome",
            "negative_control_outcome", "intervention_fidelity", *covariates,
        }
        if not isinstance(record, Mapping) or required - set(record):
            missing = required - set(record) if isinstance(record, Mapping) else required
            raise CausalProtocolError(f"record {index} missing: {', '.join(sorted(missing))}")
        unit_id = record["unit_id"]
        if not isinstance(unit_id, str) or not unit_id.strip():
            raise CausalProtocolError(f"record {index} has invalid unit_id")
        ids.append(unit_id)
        assignment = record["assignment"]
        if assignment not in groups:
            raise CausalProtocolError(f"record {index} has unknown assignment")
        received = record["treatment_received"]
        if not isinstance(received, bool):
            raise CausalProtocolError(f"record {index} treatment_received must be boolean")
        outcome = _number(record["outcome"], f"record {index} outcome")
        negative = _number(record["negative_control_outcome"], f"record {index} negative control")
        score = _number(record["intervention_fidelity"], f"record {index} intervention_fidelity")
        if not 0.0 <= score <= 1.0:
            raise CausalProtocolError(f"record {index} intervention_fidelity must be in [0, 1]")
        groups[assignment].append(outcome)
        negative_control[assignment].append(negative)
        adherence[assignment].append(received)
        fidelity.append(score)
        for name in covariates:
            covariate_values[assignment][name].append(
                _number(record[name], f"record {index} covariate {name}")
            )

    if len(ids) != len(set(ids)):
        raise CausalProtocolError("unit_id values must be unique")
    if any(len(group) < minimum_group_size for group in groups.values()):
        raise CausalProtocolError("both randomized groups must meet minimum_group_size")
    if _mean(fidelity) < minimum_fidelity:
        raise CausalProtocolError("mean intervention fidelity is below the preregistered threshold")

    balance = {
        name: _standardized_difference(
            covariate_values[treatment_label][name],
            covariate_values[control_label][name],
        )
        for name in covariates
    }
    negative_control_effect = (
        _mean(negative_control[treatment_label]) - _mean(negative_control[control_label])
    )
    itt = _mean(groups[treatment_label]) - _mean(groups[control_label])
    group_counts = {label: len(values) for label, values in groups.items()}
    result = {
        "schema": SCHEMA,
        "protocol_id": protocol["protocol_id"],
        "campaign_id": "WMC-03",
        "execution_status": "COMPLETED_RANDOMIZED_TRIAL_ANALYSIS",
        "acceptance_status": "REQUIRES_INDEPENDENT_REVIEW",
        "estimand": "intention_to_treat",
        "group_counts": group_counts,
        "intention_to_treat_difference_in_means": itt,
        "adherence_rate": {
            treatment_label: _mean([float(value) for value in adherence[treatment_label]]),
            control_label: 1.0 - _mean([float(value) for value in adherence[control_label]]),
        },
        "mean_intervention_fidelity": _mean(fidelity),
        "covariate_balance_standardized_mean_differences": balance,
        "covariate_balance_pass": all(
            math.isfinite(value) and abs(value) <= maximum_absolute_smd
            for value in balance.values()
        ),
        "negative_control_difference_in_means": negative_control_effect,
        "negative_control_review_required": abs(negative_control_effect) > 1e-12,
        "identification_assumptions": sorted(REQUIRED_ASSUMPTIONS),
        "assumptions_are_declared_not_empirically_proven": True,
        "causal_interpretation_status": "CONDITIONAL_ON_DESIGN_AND_ASSUMPTIONS",
        "independent_reproduction_status": "NOT_PERFORMED",
        "physical_or_domain_validation_status": "NOT_PERFORMED",
        "solution_or_scientific_claim": False,
        "limitations": [
            "Random assignment is asserted by the protocol and is not authenticated by this evaluator.",
            "The intention-to-treat contrast is causal only if assignment, consistency, positivity, no-interference, and measurement assumptions hold.",
            "Covariate balance is a diagnostic, not proof of successful randomization or absence of unmeasured confounding.",
            "A negative-control difference triggers review; a null result does not prove absence of bias.",
            "This evaluator does not estimate treatment-on-treated or individual counterfactual outcomes.",
            "Synthetic or benchmark data do not establish a physical-domain causal model.",
            "Independent reproduction and external review have not been performed.",
        ],
    }
    result["protocol_sha256"] = _digest(protocol)
    result["dataset_sha256"] = _digest(list(records))
    result["run_sha256"] = _digest(result)
    return result
