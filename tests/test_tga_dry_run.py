import copy
import hashlib
import json

import pytest

from imia.tga_dry_run import (
    simulate_transformation_plan,
    validate_dry_run_evidence,
)
from imia.tga_transformation_plan import create_transformation_plan


def make_plan(**overrides):
    values = {
        "plan_id": "plan-dry-run",
        "parent_gap_id": "gap-dry-run",
        "source_state_digest": "a" * 64,
        "target_state_digest": "b" * 64,
        "source_gap_digest": "c" * 64,
        "preconditions": ["source state is current"],
        "postconditions": ["target invariant holds"],
        "dependencies": [],
        "resource_budget": {
            "time_seconds": 20,
            "max_operations": 8,
            "max_memory_mb": 64,
        },
        "risk_level": "LOW",
    }
    values.update(overrides)
    return create_transformation_plan(**values)


def operation(operation_id, dependencies=(), time=2, count=1, memory=4):
    return {
        "operation_id": operation_id,
        "dependencies": list(dependencies),
        "estimated_time_seconds": time,
        "estimated_operation_count": count,
        "estimated_memory_mb": memory,
    }


def simulate(plan=None, operations=None):
    return simulate_transformation_plan(
        plan or make_plan(),
        operations if operations is not None else [
            operation("second", ["first"], time=3, count=2, memory=8),
            operation("first", time=4, count=1, memory=12),
        ],
        simulator_id="tga-static-estimator",
        simulator_version="1.0",
    )


def test_static_dry_run_is_deterministic_and_prerequisite_ordered():
    plan = make_plan()
    ops = [operation("second", ["first"], time=3, count=2, memory=8),
           operation("first", time=4, count=1, memory=12)]
    first = simulate(plan, ops)
    second = simulate(plan, list(reversed(ops)))
    assert first == second
    assert first["status"] == "STATIC_ESTIMATE_WITHIN_DECLARED_BUDGET"
    assert first["operation_order"] == ["first", "second"]
    assert first["estimated_resources"] == {
        "time_seconds": 7,
        "operation_count": 3,
        "memory_mb_aggregate": 20,
    }


def test_declared_budget_overrun_is_reported_without_execution():
    plan = make_plan(resource_budget={
        "time_seconds": 2, "max_operations": 1, "max_memory_mb": 3,
    })
    result = simulate(plan, [operation("op", time=3, count=2, memory=4)])
    assert result["status"] == "BUDGET_EXCEEDED"
    assert set(result["budget_errors"]) == {
        "TIME_BUDGET_EXCEEDED",
        "OPERATION_BUDGET_EXCEEDED",
        "MEMORY_BUDGET_EXCEEDED",
    }
    assert result["execution_observed"] is False
    assert result["actual_resource_usage"] == "NOT_MEASURED"


def test_missing_operation_dependency_blocks_static_simulation():
    result = simulate(operations=[operation("op", ["missing"])])
    assert result["status"] == "BLOCKED"
    assert result["operation_order"] == []
    assert result["operation_graph_errors"] == ["MISSING_OPERATION_DEPENDENCY:missing"]


def test_operation_cycle_blocks_static_simulation():
    result = simulate(operations=[
        operation("a", ["b"]),
        operation("b", ["a"]),
    ])
    assert result["status"] == "BLOCKED"
    assert result["operation_graph_errors"] == ["OPERATION_DEPENDENCY_CYCLE"]


def test_duplicate_ids_and_malformed_resource_estimates_are_rejected():
    with pytest.raises(ValueError, match="duplicate operation_id"):
        simulate(operations=[operation("same"), operation("same")])
    with pytest.raises(ValueError, match="positive integer"):
        simulate(operations=[operation("op", time=True)])


def test_unrecognized_operation_fields_are_rejected():
    extra = operation("op")
    extra["shell_command"] = "must never be executed"
    with pytest.raises(ValueError, match="fields do not match"):
        simulate(operations=[extra])


def test_empty_operations_and_invalid_plan_fail_closed():
    with pytest.raises(ValueError, match="must not be empty"):
        simulate(operations=[])
    plan = make_plan()
    changed = copy.deepcopy(plan)
    changed["plan_digest"] = "0" * 64
    with pytest.raises(ValueError, match="plan is invalid"):
        simulate(changed, [operation("op")])


def test_evidence_validation_binds_exact_plan_and_detects_tampering():
    plan = make_plan()
    result = simulate(plan)
    assert validate_dry_run_evidence(result, plan=plan) == []
    changed = copy.deepcopy(result)
    changed["status"] = "EXECUTED"
    assert "recomputed static analysis" in validate_dry_run_evidence(
        changed, plan=plan
    )[0]
    other_plan = make_plan(plan_id="different-plan")
    assert "different plan or state" in validate_dry_run_evidence(
        result, plan=other_plan
    )[0]


def test_dry_run_never_authorizes_execution_or_gap_closure():
    result = simulate()
    assert result["execution"] == "NOT_AUTHORIZED"
    assert result["authorization"] == "NOT_REQUESTED"
    assert result["gap_closure"] == "NOT_AUTHORIZED"
    assert result["prerequisite_completion"] == "NOT_ASSESSED"
    assert result["independent_verification"] == "NOT_PERFORMED"


def test_rehashed_forged_estimate_is_rejected_by_recomputation():
    plan = make_plan()
    result = simulate(plan)
    forged = copy.deepcopy(result)
    forged["estimated_resources"]["time_seconds"] = 1
    payload = {key: value for key, value in forged.items() if key != "simulation_digest"}
    forged["simulation_digest"] = hashlib.sha256(json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")).hexdigest()
    assert "recomputed static analysis" in validate_dry_run_evidence(
        forged, plan=plan
    )[0]


def test_unknown_evidence_fields_are_rejected_even_if_digest_is_valid():
    plan = make_plan()
    forged = simulate(plan)
    forged["shell_command"] = "not executable"
    payload = {key: value for key, value in forged.items() if key != "simulation_digest"}
    forged["simulation_digest"] = hashlib.sha256(json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")).hexdigest()
    assert "fields do not match" in validate_dry_run_evidence(
        forged, plan=plan
    )[0]
