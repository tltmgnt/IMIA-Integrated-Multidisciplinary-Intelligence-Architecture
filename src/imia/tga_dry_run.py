"""Deterministic, non-executing dry-run evidence for TGA-Ω M2.5.

This module statically evaluates a caller-declared operation DAG and resource
estimates. It does not invoke operation handlers, create subprocesses, access
external systems, or observe actual runtime resource use.
"""
from __future__ import annotations

import hashlib
import heapq
import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

from imia.tga_transformation_plan import validate_transformation_plan

SIMULATION_SCHEMA = "imia.tga.dry-run-evidence.v1"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_OPERATION_FIELDS = {
    "operation_id",
    "dependencies",
    "estimated_time_seconds",
    "estimated_operation_count",
    "estimated_memory_mb",
}
def _canonical_json(value: Any) -> bytes:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("simulation inputs must be finite JSON-compatible values") from exc


def _positive_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{field} must be a positive integer")
    return value


def _normalize_operations(operations: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    if isinstance(operations, (str, bytes)) or not isinstance(operations, Sequence):
        raise ValueError("operations must be a sequence")
    if not operations:
        raise ValueError("operations must not be empty")

    normalized: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, operation in enumerate(operations):
        if not isinstance(operation, Mapping):
            raise ValueError(f"operations[{index}] must be an object")
        if set(operation) != _OPERATION_FIELDS:
            raise ValueError(f"operations[{index}] fields do not match the dry-run contract")
        operation_id = operation.get("operation_id")
        if (
            not isinstance(operation_id, str)
            or not operation_id
            or operation_id.strip() != operation_id
        ):
            raise ValueError(f"operations[{index}].operation_id must be a non-empty trimmed string")
        if operation_id in seen:
            raise ValueError(f"duplicate operation_id: {operation_id}")
        seen.add(operation_id)

        raw_dependencies = operation.get("dependencies")
        if isinstance(raw_dependencies, (str, bytes)) or not isinstance(raw_dependencies, Sequence):
            raise ValueError(f"operations[{index}].dependencies must be a sequence")
        dependencies = list(raw_dependencies)
        if any(
            not isinstance(item, str) or not item or item.strip() != item
            for item in dependencies
        ):
            raise ValueError(f"operations[{index}].dependencies must contain trimmed IDs")
        if len(set(dependencies)) != len(dependencies):
            raise ValueError(f"operations[{index}].dependencies must be unique")
        if operation_id in dependencies:
            raise ValueError(f"operation {operation_id} cannot depend on itself")

        normalized.append({
            "operation_id": operation_id,
            "dependencies": sorted(dependencies),
            "estimated_time_seconds": _positive_int(
                operation.get("estimated_time_seconds"),
                f"operations[{index}].estimated_time_seconds",
            ),
            "estimated_operation_count": _positive_int(
                operation.get("estimated_operation_count"),
                f"operations[{index}].estimated_operation_count",
            ),
            "estimated_memory_mb": _positive_int(
                operation.get("estimated_memory_mb"),
                f"operations[{index}].estimated_memory_mb",
            ),
        })
    return sorted(normalized, key=lambda item: item["operation_id"])


def _operation_order(operations: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    by_id = {item["operation_id"]: item for item in operations}
    missing = sorted({
        dependency
        for item in operations
        for dependency in item["dependencies"]
        if dependency not in by_id
    })
    if missing:
        return [], [f"MISSING_OPERATION_DEPENDENCY:{item}" for item in missing]

    indegree = {operation_id: 0 for operation_id in by_id}
    dependents: dict[str, list[str]] = {operation_id: [] for operation_id in by_id}
    for operation_id, item in by_id.items():
        for dependency in item["dependencies"]:
            indegree[operation_id] += 1
            dependents[dependency].append(operation_id)

    ready = [operation_id for operation_id, degree in indegree.items() if degree == 0]
    heapq.heapify(ready)
    order: list[str] = []
    while ready:
        operation_id = heapq.heappop(ready)
        order.append(operation_id)
        for dependent in sorted(dependents[operation_id]):
            indegree[dependent] -= 1
            if indegree[dependent] == 0:
                heapq.heappush(ready, dependent)

    if len(order) != len(by_id):
        return [], ["OPERATION_DEPENDENCY_CYCLE"]
    return order, []


def simulate_transformation_plan(
    plan: Mapping[str, Any],
    operations: Sequence[Mapping[str, Any]],
    *,
    simulator_id: str,
    simulator_version: str,
) -> dict[str, Any]:
    """Create deterministic static dry-run evidence without executing operations.

    Resource estimates are caller-declared. Time and operation estimates are
    summed; memory is also summed as a conservative aggregate, not a measured
    peak. A within-budget result is only a comparison of declared estimates to
    the plan's declared limits.
    """
    plan_errors = validate_transformation_plan(plan)
    if plan_errors:
        raise ValueError("plan is invalid: " + "; ".join(plan_errors))
    for name, value in (
        ("simulator_id", simulator_id),
        ("simulator_version", simulator_version),
    ):
        if not isinstance(value, str) or not value or value.strip() != value:
            raise ValueError(f"{name} must be a non-empty trimmed string")

    normalized = _normalize_operations(operations)
    order, graph_errors = _operation_order(normalized)
    estimated = {
        "time_seconds": sum(item["estimated_time_seconds"] for item in normalized),
        "operation_count": sum(item["estimated_operation_count"] for item in normalized),
        "memory_mb_aggregate": sum(item["estimated_memory_mb"] for item in normalized),
    }
    limits = plan["resource_budget"]
    budget_exceeded = []
    if estimated["time_seconds"] > limits["time_seconds"]:
        budget_exceeded.append("TIME_BUDGET_EXCEEDED")
    if estimated["operation_count"] > limits["max_operations"]:
        budget_exceeded.append("OPERATION_BUDGET_EXCEEDED")
    if estimated["memory_mb_aggregate"] > limits["max_memory_mb"]:
        budget_exceeded.append("MEMORY_BUDGET_EXCEEDED")

    if graph_errors:
        status = "BLOCKED"
    elif budget_exceeded:
        status = "BUDGET_EXCEEDED"
    else:
        status = "STATIC_ESTIMATE_WITHIN_DECLARED_BUDGET"

    payload = {
        "schema": SIMULATION_SCHEMA,
        "simulation_mode": "STATIC_NON_EXECUTING",
        "plan_id": plan["plan_id"],
        "plan_digest": plan["plan_digest"],
        "source_state_digest": plan["source_state_digest"],
        "target_state_digest": plan["target_state_digest"],
        "simulator_id": simulator_id,
        "simulator_version": simulator_version,
        "operations": normalized,
        "operation_order": order,
        "operation_graph_errors": graph_errors,
        "estimated_resources": estimated,
        "declared_resource_limits": {
            "time_seconds": limits["time_seconds"],
            "operation_count": limits["max_operations"],
            "memory_mb": limits["max_memory_mb"],
        },
        "budget_errors": budget_exceeded,
        "status": status,
        "execution_observed": False,
        "actual_resource_usage": "NOT_MEASURED",
        "prerequisite_completion": "NOT_ASSESSED",
        "evidence_authenticity": "UNVERIFIED",
        "evidence_truth": "UNVERIFIED",
        "independent_verification": "NOT_PERFORMED",
        "execution": "NOT_AUTHORIZED",
        "authorization": "NOT_REQUESTED",
        "gap_closure": "NOT_AUTHORIZED",
    }
    payload["simulation_digest"] = hashlib.sha256(_canonical_json(payload)).hexdigest()
    return payload


def validate_dry_run_evidence(evidence: Any, *, plan: Mapping[str, Any]) -> list[str]:
    """Recompute static analysis, envelope integrity, and exact plan binding.

    Validation confirms internal consistency of the supplied declarations; it
    does not authenticate the producer or establish estimate accuracy.
    """
    plan_errors = validate_transformation_plan(plan)
    if plan_errors:
        return ["plan is invalid: " + "; ".join(plan_errors)]
    if not isinstance(evidence, Mapping):
        return ["dry-run evidence must be an object"]

    required = {
        "schema", "simulation_mode", "plan_id", "plan_digest",
        "source_state_digest", "target_state_digest", "simulator_id",
        "simulator_version", "operations", "operation_order",
        "operation_graph_errors", "estimated_resources",
        "declared_resource_limits", "budget_errors", "status",
        "execution_observed", "actual_resource_usage",
        "prerequisite_completion", "evidence_authenticity", "evidence_truth",
        "independent_verification", "execution", "authorization",
        "gap_closure", "simulation_digest",
    }
    if set(evidence) != required:
        return ["dry-run evidence fields do not match the versioned contract"]
    if evidence.get("schema") != SIMULATION_SCHEMA:
        return ["dry-run evidence schema is invalid"]
    if (
        evidence.get("plan_id") != plan.get("plan_id")
        or evidence.get("plan_digest") != plan.get("plan_digest")
        or evidence.get("source_state_digest") != plan.get("source_state_digest")
        or evidence.get("target_state_digest") != plan.get("target_state_digest")
    ):
        return ["dry-run evidence is bound to a different plan or state"]
    if evidence.get("simulation_mode") != "STATIC_NON_EXECUTING":
        return ["dry-run evidence mode is invalid"]
    for field in ("simulator_id", "simulator_version"):
        value = evidence.get(field)
        if not isinstance(value, str) or not value or value.strip() != value:
            return [f"{field} must be a non-empty trimmed string"]

    try:
        operations = _normalize_operations(evidence.get("operations"))
    except ValueError as exc:
        return [str(exc)]
    order, graph_errors = _operation_order(operations)
    estimated = {
        "time_seconds": sum(item["estimated_time_seconds"] for item in operations),
        "operation_count": sum(item["estimated_operation_count"] for item in operations),
        "memory_mb_aggregate": sum(item["estimated_memory_mb"] for item in operations),
    }
    limits = plan["resource_budget"]
    declared_limits = {
        "time_seconds": limits["time_seconds"],
        "operation_count": limits["max_operations"],
        "memory_mb": limits["max_memory_mb"],
    }
    budget_errors = []
    if estimated["time_seconds"] > limits["time_seconds"]:
        budget_errors.append("TIME_BUDGET_EXCEEDED")
    if estimated["operation_count"] > limits["max_operations"]:
        budget_errors.append("OPERATION_BUDGET_EXCEEDED")
    if estimated["memory_mb_aggregate"] > limits["max_memory_mb"]:
        budget_errors.append("MEMORY_BUDGET_EXCEEDED")
    expected_status = (
        "BLOCKED" if graph_errors else
        "BUDGET_EXCEEDED" if budget_errors else
        "STATIC_ESTIMATE_WITHIN_DECLARED_BUDGET"
    )
    if (
        evidence.get("operations") != operations
        or evidence.get("operation_order") != order
        or evidence.get("operation_graph_errors") != graph_errors
        or evidence.get("estimated_resources") != estimated
        or evidence.get("declared_resource_limits") != declared_limits
        or evidence.get("budget_errors") != budget_errors
        or evidence.get("status") != expected_status
    ):
        return ["dry-run evidence does not match recomputed static analysis"]

    boundaries = {
        "execution_observed": False,
        "actual_resource_usage": "NOT_MEASURED",
        "prerequisite_completion": "NOT_ASSESSED",
        "evidence_authenticity": "UNVERIFIED",
        "evidence_truth": "UNVERIFIED",
        "independent_verification": "NOT_PERFORMED",
        "execution": "NOT_AUTHORIZED",
        "authorization": "NOT_REQUESTED",
        "gap_closure": "NOT_AUTHORIZED",
    }
    if any(evidence.get(key) != value for key, value in boundaries.items()):
        return ["dry-run evidence authority or observation boundary is invalid"]

    digest = evidence.get("simulation_digest")
    if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
        return ["simulation_digest must be a lowercase SHA-256 digest"]
    payload = {key: value for key, value in evidence.items() if key != "simulation_digest"}
    try:
        expected = hashlib.sha256(_canonical_json(payload)).hexdigest()
    except ValueError as exc:
        return [str(exc)]
    if digest != expected:
        return ["simulation_digest does not match canonical evidence payload"]
    return []
