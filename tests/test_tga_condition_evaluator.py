import hashlib
import json

import pytest

from imia.tga_condition_evaluator import (
    create_condition_evidence,
    evaluate_plan_conditions,
)
from imia.tga_transformation_plan import create_transformation_plan


def make_plan():
    return create_transformation_plan(
        plan_id="plan-eval",
        parent_gap_id="gap-eval",
        source_state_digest="a" * 64,
        target_state_digest="b" * 64,
        source_gap_digest="c" * 64,
        preconditions=["source snapshot is current", "policy is available"],
        postconditions=["target invariant holds"],
        dependencies=[],
        resource_budget={"time_seconds": 60, "max_operations": 10, "max_memory_mb": 128},
        risk_level="MODERATE",
    )


def evidence(plan, phase, condition, state, outcome="SATISFIED"):
    return create_condition_evidence(
        plan_digest=plan["plan_digest"], phase=phase, condition=condition,
        state_digest=state, evidence_ref="evidence://record/1", outcome=outcome,
    )


def test_missing_evidence_remains_not_assessed():
    result = evaluate_plan_conditions(make_plan())
    assert result["preconditions"]["status"] == "NOT_ASSESSED"
    assert result["postconditions"]["status"] == "NOT_ASSESSED"
    assert all(row["reason"] == "MISSING_EVIDENCE"
               for row in result["preconditions"]["conditions"])


def test_correctly_bound_records_report_claims_not_verified_facts():
    plan = make_plan()
    pre = {condition: evidence(plan, "PRECONDITION", condition, "a" * 64)
           for condition in plan["preconditions"]}
    post = {condition: evidence(plan, "POSTCONDITION", condition, "b" * 64)
            for condition in plan["postconditions"]}
    result = evaluate_plan_conditions(
        plan, precondition_evidence=pre, postcondition_evidence=post
    )
    assert result["preconditions"]["status"] == "CLAIMED_SATISFIED"
    assert result["postconditions"]["status"] == "CLAIMED_SATISFIED"
    assert result["evidence_authenticity"] == "NOT_ASSESSED"
    assert result["evidence_truth"] == "NOT_ESTABLISHED"
    assert result["independent_verification"] == "NOT_PERFORMED"


def test_declared_negative_outcome_is_preserved():
    plan = make_plan()
    condition = plan["preconditions"][0]
    record = evidence(plan, "PRECONDITION", condition, "a" * 64, "NOT_SATISFIED")
    result = evaluate_plan_conditions(plan, precondition_evidence={condition: record})
    assert result["preconditions"]["status"] == "CLAIMED_NOT_SATISFIED"


def test_unknown_outcome_is_not_promoted():
    plan = make_plan()
    first, second = plan["preconditions"]
    records = {
        first: evidence(plan, "PRECONDITION", first, "a" * 64, "UNKNOWN"),
        second: evidence(plan, "PRECONDITION", second, "a" * 64, "SATISFIED"),
    }
    result = evaluate_plan_conditions(plan, precondition_evidence=records)
    assert result["preconditions"]["status"] == "UNKNOWN"
    assert result["preconditions"]["conditions"][0]["status"] == "UNKNOWN"


def test_unknown_plus_missing_evidence_remains_not_assessed():
    plan = make_plan()
    first = plan["preconditions"][0]
    record = evidence(plan, "PRECONDITION", first, "a" * 64, "UNKNOWN")
    result = evaluate_plan_conditions(plan, precondition_evidence={first: record})
    assert result["preconditions"]["conditions"][0]["status"] == "UNKNOWN"
    assert result["preconditions"]["conditions"][1]["status"] == "NOT_ASSESSED"
    assert result["preconditions"]["status"] == "NOT_ASSESSED"


@pytest.mark.parametrize("field,value", [
    ("plan_digest", "d" * 64),
    ("phase", "POSTCONDITION"),
    ("condition", "different condition"),
    ("state_digest", "e" * 64),
])
def test_wrong_bindings_remain_not_assessed(field, value):
    plan = make_plan()
    condition = plan["preconditions"][0]
    record = evidence(plan, "PRECONDITION", condition, "a" * 64)
    record[field] = value
    record["evidence_digest"] = hashlib.sha256(json.dumps(
        {key: item for key, item in record.items() if key != "evidence_digest"},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    ).encode()).hexdigest()
    result = evaluate_plan_conditions(plan, precondition_evidence={condition: record})
    assert result["preconditions"]["conditions"][0]["status"] == "NOT_ASSESSED"


def test_payload_tampering_is_detected():
    plan = make_plan()
    condition = plan["preconditions"][0]
    record = evidence(plan, "PRECONDITION", condition, "a" * 64)
    record["evidence_ref"] = "evidence://tampered"
    result = evaluate_plan_conditions(plan, precondition_evidence={condition: record})
    row = result["preconditions"]["conditions"][0]
    assert row["status"] == "NOT_ASSESSED"
    assert any("evidence_digest" in error for error in row["errors"])


def test_invalid_plan_is_rejected_before_evaluation():
    plan = make_plan()
    plan["execution"] = "AUTHORIZED"
    with pytest.raises(ValueError, match="invalid transformation plan"):
        evaluate_plan_conditions(plan)


def test_evaluation_never_authorizes_execution_or_closure():
    result = evaluate_plan_conditions(make_plan())
    assert result["execution"] == "NOT_AUTHORIZED"
    assert result["authorization"] == "NOT_REQUESTED"
    assert result["gap_closure"] == "NOT_AUTHORIZED"


def test_empty_evidence_mappings_are_safe_defaults():
    result = evaluate_plan_conditions(
        make_plan(), precondition_evidence={}, postcondition_evidence={}
    )
    assert result["preconditions"]["status"] == "NOT_ASSESSED"
