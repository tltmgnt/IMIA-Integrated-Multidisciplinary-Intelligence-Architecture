"""Milestone 38: claim robustness and intervention-response validation.

Consumes explicit baseline/scenario outputs and intervention observations. It
does not run scientific models or identify causal effects from observational data.
"""
from __future__ import annotations

from hashlib import sha256
import json
import math
from typing import Any, Iterable, Mapping

METRIC_DIRECTIONS = frozenset({"STABLE", "NON_DECREASING", "NON_INCREASING"})
CAUSAL_DIRECTIONS = frozenset({"POSITIVE", "NEGATIVE", "ZERO", "ANY"})


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value: Any) -> str:
    return sha256(_canonical(value)).hexdigest()


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be numeric")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{field} must be finite")
    return result


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def evaluate_claim_robustness(
    *, claim_id: str, claim_sha256: str,
    baseline_metrics: Mapping[str, float],
    metric_contracts: Mapping[str, Mapping[str, Any]],
    scenarios: Iterable[Mapping[str, Any]],
    relative_epsilon: float = 1e-12,
) -> dict[str, Any]:
    """Evaluate caller-supplied scenario outputs against explicit metric contracts."""
    claim_id = _text(claim_id, "claim_id")
    if not isinstance(claim_sha256, str) or len(claim_sha256) != 64 or any(
        c not in "0123456789abcdef" for c in claim_sha256.lower()
    ):
        raise ValueError("claim_sha256 must be a SHA-256 hex digest")
    if not isinstance(baseline_metrics, Mapping) or not baseline_metrics:
        raise ValueError("baseline_metrics must be a non-empty mapping")
    if not isinstance(metric_contracts, Mapping) or set(metric_contracts) != set(baseline_metrics):
        raise ValueError("metric_contracts must define every baseline metric exactly")
    epsilon = _number(relative_epsilon, "relative_epsilon")
    if epsilon <= 0:
        raise ValueError("relative_epsilon must be positive")
    baseline = {k: _number(v, f"baseline_metrics.{k}") for k, v in baseline_metrics.items()}
    contracts = {}
    for name, contract in metric_contracts.items():
        if not isinstance(name, str) or not name or not isinstance(contract, Mapping):
            raise ValueError("each metric contract must be a named mapping")
        direction = contract.get("direction")
        tolerance = _number(contract.get("tolerance"), f"{name}.tolerance")
        if direction not in METRIC_DIRECTIONS or tolerance < 0:
            raise ValueError(f"invalid direction or tolerance for metric {name}")
        contracts[name] = {"direction": direction, "tolerance": tolerance}
    scenario_list = list(scenarios)
    if not scenario_list:
        raise ValueError("at least one scenario is required")
    seen = set()
    rows = []
    for scenario in scenario_list:
        if not isinstance(scenario, Mapping):
            raise TypeError("each scenario must be a mapping")
        sid = _text(scenario.get("scenario_id"), "scenario_id")
        if sid in seen:
            raise ValueError(f"duplicate scenario_id: {sid}")
        seen.add(sid)
        values = scenario.get("metrics")
        if not isinstance(values, Mapping) or set(values) != set(baseline):
            raise ValueError(f"scenario {sid} must provide exactly the baseline metrics")
        evaluated = {}
        for name, base in baseline.items():
            observed = _number(values[name], f"{sid}.metrics.{name}")
            delta = observed - base
            contract = contracts[name]
            direction = contract["direction"]
            tolerance = contract["tolerance"]
            if direction == "STABLE":
                passed = abs(delta) <= tolerance
            elif direction == "NON_DECREASING":
                passed = delta >= -tolerance
            else:
                passed = delta <= tolerance
            evaluated[name] = {
                "baseline": base, "scenario_value": observed,
                "absolute_delta": delta,
                "relative_delta": abs(delta) / max(abs(base), epsilon),
                "expected_direction": direction, "tolerance": tolerance,
                "passed": passed,
            }
        rows.append({
            "scenario_id": sid,
            "perturbation": scenario.get("perturbation", {}),
            "metrics": evaluated,
            "passed": all(item["passed"] for item in evaluated.values()),
        })
    total = sum(len(row["metrics"]) for row in rows)
    passed_count = sum(item["passed"] for row in rows for item in row["metrics"].values())
    failed = [
        f"{row['scenario_id']}:{name}"
        for row in rows for name, item in row["metrics"].items() if not item["passed"]
    ]
    result = {
        "schema": "imia.claim-robustness-assessment/1.0",
        "claim_id": claim_id, "claim_sha256": claim_sha256,
        "scenario_count": len(rows), "metric_evaluation_count": total,
        "passed_metric_evaluations": passed_count,
        "pass_ratio": passed_count / total if total else 0.0,
        "scenario_results": rows, "failed_conditions": failed,
        "status": "ROBUST_WITHIN_TESTED_SCENARIOS" if not failed else "SENSITIVITY_DETECTED",
        "scope": "Only supplied scenarios and declared metric contracts were evaluated.",
        "governance": {
            "claim_state_changed": False,
            "automatic_claim_rejection": False,
            "human_review_required": True,
            "scenario_outputs_externally_generated": True,
        },
    }
    result["assessment_sha256"] = _digest(result)
    return result


def evaluate_intervention_consistency(
    *, claim_id: str, claim_sha256: str,
    interventions: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    """Compare declared intervention predictions with supplied observed effects."""
    claim_id = _text(claim_id, "claim_id")
    if not isinstance(claim_sha256, str) or len(claim_sha256) != 64 or any(
        c not in "0123456789abcdef" for c in claim_sha256.lower()
    ):
        raise ValueError("claim_sha256 must be a SHA-256 hex digest")
    items = list(interventions)
    if not items:
        raise ValueError("at least one intervention is required")
    seen = set()
    rows = []
    for item in items:
        if not isinstance(item, Mapping):
            raise TypeError("each intervention must be a mapping")
        iid = _text(item.get("intervention_id"), "intervention_id")
        if iid in seen:
            raise ValueError(f"duplicate intervention_id: {iid}")
        seen.add(iid)
        predicted = _number(item.get("predicted_effect"), f"{iid}.predicted_effect")
        observed = _number(item.get("observed_effect"), f"{iid}.observed_effect")
        tolerance = _number(item.get("tolerance"), f"{iid}.tolerance")
        expected = item.get("expected_direction")
        if expected not in CAUSAL_DIRECTIONS or tolerance < 0:
            raise ValueError(f"invalid expected_direction or tolerance for {iid}")
        sign = "POSITIVE" if observed > tolerance else "NEGATIVE" if observed < -tolerance else "ZERO"
        direction_pass = expected == "ANY" or sign == expected
        error = abs(predicted - observed)
        rows.append({
            "intervention_id": iid, "predicted_effect": predicted,
            "observed_effect": observed, "absolute_prediction_error": error,
            "tolerance": tolerance, "observed_direction": sign,
            "expected_direction": expected,
            "direction_matches": direction_pass,
            "prediction_within_tolerance": error <= tolerance,
            "evidence_ref": _text(item.get("evidence_ref"), f"{iid}.evidence_ref"),
            "design": item.get("design", "UNSPECIFIED"),
        })
    mismatches = [row["intervention_id"] for row in rows
                  if not row["direction_matches"] or not row["prediction_within_tolerance"]]
    result = {
        "schema": "imia.intervention-consistency-assessment/1.0",
        "claim_id": claim_id, "claim_sha256": claim_sha256,
        "intervention_count": len(rows), "intervention_results": rows,
        "inconsistent_interventions": mismatches,
        "status": "CONSISTENT_WITH_SUPPLIED_INTERVENTIONS" if not mismatches
                  else "INTERVENTION_DISAGREEMENT",
        "interpretation": (
            "This checks predictions against supplied intervention records; it does not establish causal identification."
        ),
        "governance": {
            "claim_state_changed": False,
            "causal_truth_established": False,
            "human_review_required": True,
            "intervention_design_independently_validated": False,
        },
    }
    result["assessment_sha256"] = _digest(result)
    return result


def compare_causal_structures(
    *, claim_id: str, reference_edges: Iterable[Iterable[str]],
    alternative_edges: Iterable[Iterable[str]],
) -> dict[str, Any]:
    """Report declared graph differences; graph comparison is not causal discovery."""
    claim_id = _text(claim_id, "claim_id")

    def normalize(edges: Iterable[Iterable[str]]) -> set[tuple[str, str]]:
        normalized = set()
        for edge in edges:
            pair = list(edge)
            if len(pair) != 2:
                raise ValueError("each causal edge must contain exactly two node IDs")
            left, right = (_text(pair[0], "edge source"), _text(pair[1], "edge target"))
            if left == right:
                raise ValueError("self-loop edges are not accepted")
            normalized.add((left, right))
        return normalized

    reference = normalize(reference_edges)
    alternative = normalize(alternative_edges)
    result = {
        "schema": "imia.causal-structure-comparison/1.0",
        "claim_id": claim_id,
        "reference_edges": [list(edge) for edge in sorted(reference)],
        "alternative_edges": [list(edge) for edge in sorted(alternative)],
        "shared_edges": [list(edge) for edge in sorted(reference & alternative)],
        "removed_edges": [list(edge) for edge in sorted(reference - alternative)],
        "added_edges": [list(edge) for edge in sorted(alternative - reference)],
        "structurally_equivalent": reference == alternative,
        "interpretation": "Structural comparison of supplied graphs only; no causal direction or effect is empirically identified.",
        "governance": {"claim_state_changed": False, "human_review_required": True},
    }
    result["comparison_sha256"] = _digest(result)
    return result
