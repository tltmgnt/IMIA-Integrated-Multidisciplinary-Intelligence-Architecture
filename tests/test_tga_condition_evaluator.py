import copy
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
        plan_id="plan-1",
        parent_gap_id="gap-1",
        source_state_digest="a" * 64,
        target_state_digest="b" * 64,
        source_gap_digest="c" * 64,
        preconditions=["source snapshot is current", "policy is available"],
        postconditions=["target invariant holds"],
        dependencies=[],
        resource_budget={"time_seconds": 60, "max_operations": 10, "max_memory_mb": 128},
        risk_level="LOW",
    )


def evidence(plan, phase, condition, outcome="SUPPORTS", **overrides):
    values = {
        "evidence_id": f"e-{phase.lower()}-{condition[:5]}",
        "plan": plan,
        "phase": phase,
        "condition": condition,
        "observed_state_digest": (
            plan["source_state_digest"] if phase == "PRECONDITION"
            else plan["target_state_digest"]
        ),
        "evidence_artifact_digest": "d" * 64,
        "evaluation_context_digest": "e" * 64,
        "method_id": "fixture-validator",
        "method_version": "1.0",
        "outcome": outcome,
    }
    values.update(overrides)
    return create_condition_evidence(**values)


def test_missing_evidence_remains_not_assessed_and_never_authorizes():
    result = evaluate_plan_conditions(make_plan(), [])
    assert result["precondition_assessment"] == "NOT_ASSESSED"
    assert result["postcondition_assessment"] == "NOT_ASSESSED"
    assert all(row["status"] == "NOT_ASSESSED" for row in result["preconditions"])
    assert result["execution"] == "NOT_AUTHORIZED"
    assert result["authorization"] == "NOT_REQUESTED"
    assert result["gap_closure"] == "NOT_AUTHORIZED"


def test_supported_preconditions_do_not_imply_postconditions_or_execution():
    plan = make_plan()
    records = [
        evidence(plan, "PRECONDITION", "source snapshot is current"),
        evidence(plan, "PRECONDITION", "policy is available"),
    ]
    result = evaluate_plan_conditions(plan, records)
    assert result["precondition_assessment"] == "ALL_SUPPORTED"
    assert result["postcondition_assessment"] == "NOT_ASSESSED"
    assert result["evidence_authenticity"] == "UNVERIFIED"
    assert result["evidence_truth"] == "UNVERIFIED"
    assert result["execution"] == "NOT_AUTHORIZED"


def test_postcondition_requires_observed_target_state_digest():
    plan = make_plan()
    record = evidence(
        plan, "POSTCONDITION", "target invariant holds",
        observed_state_digest=plan["source_state_digest"],
    )
    result = evaluate_plan_conditions(plan, [record])
    assert result["postconditions"][0]["status"] == "STALE"
    assert result["postcondition_assessment"] == "STALE"


def test_wrong_plan_digest_is_stale_even_when_evidence_envelope_is_rehashed():
    plan = make_plan()
    record = evidence(plan, "PRECONDITION", "source snapshot is current")
    record["plan_digest"] = "f" * 64
    payload = {key: value for key, value in record.items() if key != "evidence_digest"}
    record["evidence_digest"] = hashlib.sha256(json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    ).encode()).hexdigest()
    result = evaluate_plan_conditions(plan, [record])
    assert result["preconditions"][0]["status"] == "STALE"


def test_tampered_evidence_digest_is_invalid():
    plan = make_plan()
    record = evidence(plan, "PRECONDITION", "source snapshot is current")
    record["outcome"] = "CONTRADICTS"
    result = evaluate_plan_conditions(plan, [record])
    assert result["preconditions"][0]["status"] == "INVALID"
    assert result["precondition_assessment"] == "INVALID"


def test_conflicting_evidence_is_preserved_not_averaged():
    plan = make_plan()
    records = [
        evidence(plan, "PRECONDITION", "source snapshot is current", "SUPPORTS"),
        evidence(
            plan, "PRECONDITION", "source snapshot is current", "CONTRADICTS",
            evidence_id="e-conflict",
        ),
    ]
    result = evaluate_plan_conditions(plan, records)
    assert result["preconditions"][0]["status"] == "CONFLICTED"
    assert result["precondition_assessment"] == "CONFLICTED"
    assert len(result["preconditions"][0]["evidence_ids"]) == 2


def test_explicit_contradiction_is_not_reported_as_supported():
    plan = make_plan()
    record = evidence(
        plan, "PRECONDITION", "source snapshot is current", "CONTRADICTS"
    )
    result = evaluate_plan_conditions(plan, [record])
    assert result["preconditions"][0]["status"] == "CONTRADICTED"
    assert result["precondition_assessment"] == "CONTRADICTED"


def test_unknown_condition_record_is_not_used_for_declared_condition():
    plan = make_plan()
    record = evidence(plan, "PRECONDITION", "source snapshot is current")
    record["condition"] = "different condition"
    result = evaluate_plan_conditions(plan, [record])
    assert result["preconditions"][0]["status"] == "NOT_ASSESSED"


def test_invalid_plan_and_non_sequence_evidence_fail_closed():
    plan = make_plan()
    changed = copy.deepcopy(plan)
    changed["plan_digest"] = "0" * 64
    with pytest.raises(ValueError, match="plan is invalid"):
        evaluate_plan_conditions(changed, [])
    with pytest.raises(ValueError, match="sequence"):
        evaluate_plan_conditions(plan, "not-a-sequence")


def test_evidence_constructor_rejects_undeclared_condition_and_bad_digest():
    plan = make_plan()
    with pytest.raises(ValueError, match="not declared"):
        evidence(plan, "PRECONDITION", "invented condition")
    with pytest.raises(ValueError, match="SHA-256"):
        evidence(
            plan, "PRECONDITION", "source snapshot is current",
            evidence_artifact_digest="not-a-digest",
        )

def test_duplicate_evidence_ids_are_invalid_and_reported():
    plan = make_plan()
    record = evidence(plan, "PRECONDITION", "source snapshot is current")
    result = evaluate_plan_conditions(plan, [record, copy.deepcopy(record)])
    assert result["preconditions"][0]["status"] == "INVALID"
    assert result["duplicate_evidence_ids"] == [record["evidence_id"]]


def test_integrity_failure_dominates_contradictory_phase_summary():
    plan = make_plan()
    contradiction = evidence(
        plan, "PRECONDITION", "source snapshot is current", "CONTRADICTS"
    )
    invalid = evidence(plan, "PRECONDITION", "policy is available")
    invalid["outcome"] = "SUPPORTS"
    result = evaluate_plan_conditions(plan, [contradiction, invalid])
    assert result["precondition_assessment"] == "INVALID"


def test_unmatched_evidence_is_counted_and_does_not_satisfy_conditions():
    plan = make_plan()
    record = evidence(plan, "PRECONDITION", "source snapshot is current")
    record["condition"] = "not declared"
    result = evaluate_plan_conditions(plan, [record])
    assert result["preconditions"][0]["status"] == "NOT_ASSESSED"
    assert result["unmatched_or_malformed_record_count"] == 1


def test_evidence_constructor_rejects_non_string_phase_and_outcome():
    plan = make_plan()
    common = {
        "evidence_id": "bad-input",
        "plan": plan,
        "condition": "source snapshot is current",
        "observed_state_digest": plan["source_state_digest"],
        "evidence_artifact_digest": "d" * 64,
        "evaluation_context_digest": "e" * 64,
        "method_id": "fixture-validator",
        "method_version": "1.0",
        "outcome": "SUPPORTS",
    }
    with pytest.raises(ValueError, match="phase"):
        create_condition_evidence(**{**common, "phase": []})
    with pytest.raises(ValueError, match="outcome"):
        create_condition_evidence(**{**common, "phase": "PRECONDITION", "outcome": []})
