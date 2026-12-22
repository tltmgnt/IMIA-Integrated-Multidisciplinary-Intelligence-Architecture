"""Bounded execution, replay, and prediction comparison for IMIA plans.

Only the repository's bounded integer workflow is executable here. Successful
execution or replay is not scientific acceptance and does not make an artifact
independent primary evidence.
"""
from __future__ import annotations

import json
from hashlib import sha256
from typing import Any, Mapping

from imia.experiment import create_experiment_record, replay_experiment


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


def _validate_expectation(expectation: Any) -> dict[str, Any]:
    if not isinstance(expectation, Mapping):
        raise ValueError("preregistered_expectation must be an object")
    allowed = {"candidate_status", "objective_value", "assignment"}
    if not expectation or set(expectation) - allowed:
        raise ValueError("expectation must contain supported, explicit comparison fields")
    if "candidate_status" in expectation and expectation["candidate_status"] not in {
        "CANDIDATE", "NO_FEASIBLE_SOLUTION"
    }:
        raise ValueError("unsupported expected candidate_status")
    if "objective_value" in expectation and (
        expectation["objective_value"] is not None
        and type(expectation["objective_value"]) is not int
    ):
        raise ValueError("expected objective_value must be an integer or null")
    if "assignment" in expectation:
        assignment = expectation["assignment"]
        if assignment is not None and (
            not isinstance(assignment, Mapping)
            or any(not isinstance(k, str) or type(v) is not int for k, v in assignment.items())
        ):
            raise ValueError("expected assignment must map variable names to integers")
    return dict(expectation)


def execute_experiment_plan(
    plan: Mapping[str, Any],
    problem: Mapping[str, Any],
    *,
    preregistered_expectation: Mapping[str, Any] | None = None,
    max_states: int = 100_000,
    software_version: str = "0.1.0",
    environment: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute one review-ready plan using IMIA's bounded integer workflow.

    The supplied expectation must have been fixed before execution by the caller.
    This function records it but cannot prove when or by whom it was registered.
    """
    if not isinstance(plan, Mapping):
        raise ValueError("plan must be an object")
    if not isinstance(problem, Mapping):
        raise ValueError("problem must be an object")
    design = plan.get("experiment_design")
    if not isinstance(design, Mapping):
        raise ValueError("plan.experiment_design must be an object")
    if design.get("status") != "READY_FOR_EXPERT_REVIEW":
        raise ValueError("experiment plan is not ready for expert review")
    if design.get("preregistered") is not True:
        raise ValueError("experiment plan must be marked preregistered")
    if design.get("execution_status") != "NOT_EXECUTED":
        raise ValueError("plan must be an unexecuted plan")
    gap_id = plan.get("gap_id")
    if not isinstance(gap_id, str) or not gap_id.strip():
        raise ValueError("plan.gap_id must be a non-empty string")
    expected = _validate_expectation(preregistered_expectation) if preregistered_expectation is not None else None

    record = create_experiment_record(
        dict(problem), max_states=max_states, software_version=software_version,
        environment=dict(environment or {}),
    )
    replay = replay_experiment(record)
    artifact = record["run_artifact"]
    candidate = artifact["candidate"]
    observed = {
        "candidate_status": candidate["status"],
        "objective_value": candidate["objective_value"],
        "assignment": candidate["assignment"],
    }
    if not replay["valid"] or not replay["reproduced"]:
        comparison = {"status": "REPLAY_FAILED", "matched_fields": [],
                      "mismatched_fields": ["reproducibility"], "compared_fields": []}
    elif expected is None:
        comparison = {"status": "NOT_COMPARED", "matched_fields": [],
                      "mismatched_fields": [], "compared_fields": []}
    else:
        matched, mismatched = [], []
        for field, value in expected.items():
            (matched if observed[field] == value else mismatched).append(field)
        comparison = {
            "status": "PREDICTION_MATCH" if not mismatched else "PREDICTION_MISMATCH",
            "matched_fields": matched, "mismatched_fields": mismatched,
            "compared_fields": list(expected),
        }

    execution = {
        "schema": "imia.experiment-execution/1.0",
        "gap_id": gap_id,
        "plan_hypothesis_ids": [h.get("id") for h in plan.get("hypotheses", [])
                                if isinstance(h, Mapping) and isinstance(h.get("id"), str)],
        "experiment_record": record,
        "replay": replay,
        "preregistered_expectation": expected,
        "observed": observed,
        "prediction_comparison": comparison,
        "execution_status": "EXECUTED",
        "evidence_candidate": {
            "record_digest": record["experiment_digest"],
            "result_digest": record["result_digest"],
            "traceable": False,
            "independent_review_required": True,
            "note": "A computational record is not automatically primary scientific evidence.",
        },
        "governance": {
            "scientific_acceptance": "NOT_EVALUATED",
            "claim_supported": False,
            "reason": "Execution and deterministic replay do not establish scientific truth.",
        },
    }
    execution["execution_digest"] = _digest(execution)
    return execution


def verify_execution_package(package: Mapping[str, Any]) -> dict[str, Any]:
    """Check package integrity and rerun the embedded experiment."""
    if not isinstance(package, Mapping):
        return {"valid": False, "reproduced": False, "errors": ["package must be an object"]}
    payload = dict(package)
    claimed = payload.pop("execution_digest", None)
    errors = []
    try:
        if not isinstance(claimed, str) or _digest(payload) != claimed:
            errors.append("execution package digest mismatch")
    except (TypeError, ValueError):
        errors.append("execution package is not canonical JSON")
    record = package.get("experiment_record")
    if not isinstance(record, Mapping):
        errors.append("experiment record missing")
        return {"valid": False, "reproduced": False, "errors": errors}
    replay = replay_experiment(dict(record))
    if not replay["valid"] or not replay["reproduced"]:
        errors.extend(replay["errors"] or ["experiment replay failed"])
    return {"valid": not errors, "reproduced": replay.get("reproduced", False) and not errors,
            "errors": errors, "record_digest": record.get("experiment_digest"),
            "execution_digest": claimed}
