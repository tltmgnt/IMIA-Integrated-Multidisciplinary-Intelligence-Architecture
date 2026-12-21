"""Reproducible computational experiment records and deterministic replay.

Replay re-executes only the repository's bounded, deterministic IMIA workflow.
It does not rerun arbitrary user code or external experiments.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from typing import Any

from imia.workflow import run_problem


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


def _artifact_digest_valid(artifact: dict[str, Any]) -> bool:
    if not isinstance(artifact, dict) or not isinstance(artifact.get("artifact_digest"), str):
        return False
    payload = dict(artifact)
    expected = payload.pop("artifact_digest")
    return _digest(payload) == expected


def _event_chain_errors(artifact: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    audit = artifact.get("audit")
    if not isinstance(audit, dict) or not isinstance(audit.get("events"), list):
        return ["run artifact audit events are missing"]
    previous = "0" * 64
    for index, event in enumerate(audit["events"], start=1):
        if not isinstance(event, dict):
            errors.append(f"audit event {index} is not an object")
            continue
        payload = dict(event)
        claimed = payload.pop("event_digest", None)
        if event.get("sequence") != index:
            errors.append(f"audit event {index} has an invalid sequence")
        if event.get("previous_digest") != previous:
            errors.append(f"audit event {index} has an invalid previous digest")
        if not isinstance(claimed, str) or _digest(payload) != claimed:
            errors.append(f"audit event {index} digest mismatch")
        previous = claimed if isinstance(claimed, str) else ""
    if audit.get("head_digest") != previous:
        errors.append("audit head digest mismatch")
    return errors


def _replay_projection(artifact: dict[str, Any]) -> dict[str, Any]:
    """Fields expected to remain stable across executions."""
    return {
        "schema": artifact.get("schema"),
        "problem": artifact.get("problem"),
        "problem_digest": artifact.get("problem_digest"),
        "system_representation": artifact.get("system_representation"),
        "method_selection": artifact.get("method_selection"),
        "candidate": artifact.get("candidate"),
        "verification": artifact.get("verification"),
        "disposition": artifact.get("disposition"),
        "limitations": artifact.get("limitations"),
    }


def create_experiment_record(
    problem: dict[str, Any],
    *,
    max_states: int = 100_000,
    software_version: str = "0.1.0",
    environment: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute and preserve the declared input, configuration, result, and digests."""
    if not isinstance(software_version, str) or not software_version.strip():
        raise ValueError("software_version must be a non-empty string")
    environment_data = environment or {}
    # Ensure metadata is JSON-compatible and rejects NaN/Infinity.
    _canonical(environment_data)
    artifact = run_problem(problem, max_states=max_states)
    record = {
        "schema": "imia.computational-experiment/1.0",
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "software_version": software_version,
        "execution": {"engine": "imia.workflow.run_problem", "max_states": max_states},
        "environment": environment_data,
        "problem_digest": _digest(problem),
        "result_digest": _digest(_replay_projection(artifact)),
        "run_artifact": artifact,
        "replay_policy": {
            "mode": "deterministic_reexecution",
            "scope": "bounded_integer_workflow",
            "requires_same_problem_and_execution_budget": True,
        },
    }
    record["experiment_digest"] = _digest(record)
    return record


def replay_experiment(record: dict[str, Any]) -> dict[str, Any]:
    """Validate retained digests and deterministically re-execute a recorded experiment."""
    errors: list[str] = []
    if not isinstance(record, dict):
        return {"valid": False, "reproduced": False, "errors": ["record must be an object"]}
    if record.get("schema") != "imia.computational-experiment/1.0":
        errors.append("unsupported experiment record schema")
    claimed_digest = record.get("experiment_digest")
    record_payload = dict(record)
    record_payload.pop("experiment_digest", None)
    try:
        if not isinstance(claimed_digest, str) or _digest(record_payload) != claimed_digest:
            errors.append("experiment record digest mismatch")
    except (TypeError, ValueError):
        errors.append("experiment record contains non-canonical JSON values")
    artifact = record.get("run_artifact")
    if not isinstance(artifact, dict):
        errors.append("run_artifact is missing or invalid")
        return {"valid": False, "reproduced": False, "errors": errors}
    if not _artifact_digest_valid(artifact):
        errors.append("run artifact digest mismatch")
    errors.extend(_event_chain_errors(artifact))
    problem = record.get("problem")
    # Version 1 stores the problem in the run artifact; retain compatibility with that shape.
    if problem is None:
        problem = artifact.get("problem")
    try:
        if _digest(problem) != record.get("problem_digest"):
            errors.append("problem digest mismatch")
    except (TypeError, ValueError):
        errors.append("problem is missing or not canonical JSON")
    if errors:
        return {"valid": False, "reproduced": False, "errors": errors}
    execution = record.get("execution", {})
    try:
        replayed = run_problem(problem, max_states=execution.get("max_states", 100_000))
    except (TypeError, ValueError) as exc:
        return {"valid": False, "reproduced": False, "errors": [f"re-execution failed: {exc}"]}
    original_projection = _replay_projection(artifact)
    replay_projection = _replay_projection(replayed)
    reproduced = original_projection == replay_projection
    if not reproduced:
        errors.append("deterministic replay output differs from retained run")
    if _digest(original_projection) != record.get("result_digest"):
        errors.append("retained result digest mismatch")
    return {
        "valid": not errors,
        "reproduced": reproduced and not errors,
        "errors": errors,
        "original_result_digest": record.get("result_digest"),
        "replayed_result_digest": _digest(replay_projection),
        "replay_engine": execution.get("engine"),
    }
