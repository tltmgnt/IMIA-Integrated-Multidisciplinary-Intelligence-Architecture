import copy
import hashlib
import json

import pytest

from imia.tga_transformation_plan import (
    PLAN_SCHEMA,
    create_transformation_plan,
    validate_transformation_plan,
    verify_plan_integrity,
)


DIGEST_A = "a" * 64
DIGEST_B = "b" * 64
DIGEST_C = "c" * 64


def make_plan(**overrides):
    values = {
        "plan_id": "plan-001",
        "parent_gap_id": "gap-001",
        "source_state_digest": DIGEST_A,
        "target_state_digest": DIGEST_B,
        "source_gap_digest": DIGEST_C,
        "preconditions": ["source state is current", "authorization policy is available"],
        "postconditions": ["target invariants hold", "no unrelated state changed"],
        "dependencies": ["plan-prerequisite-1"],
        "resource_budget": {
            "time_seconds": 120,
            "max_operations": 20,
            "max_memory_mb": 512,
        },
        "risk_level": "MODERATE",
    }
    values.update(overrides)
    return create_transformation_plan(**values)


def test_plan_is_digest_bound_and_explicitly_non_executable():
    plan = make_plan()
    assert plan["schema"] == PLAN_SCHEMA
    assert verify_plan_integrity(plan)
    assert plan["execution"] == "NOT_AUTHORIZED"
    assert plan["authorization"]["status"] == "NOT_REQUESTED"
    assert plan["authorization"]["authorized_plan_digest"] is None
    assert plan["assurance"]["postconditions_verified"] == "NOT_PERFORMED"


def test_plan_digest_is_deterministic_for_same_contract():
    assert make_plan() == make_plan()


def test_mutating_any_bound_plan_field_invalidates_digest():
    plan = make_plan()
    changed = copy.deepcopy(plan)
    changed["resource_budget"]["max_operations"] += 1
    assert not verify_plan_integrity(changed)
    assert any("plan_digest" in error for error in validate_transformation_plan(changed))


def test_rejects_malformed_state_and_gap_digests():
    for field in ("source_state_digest", "target_state_digest", "source_gap_digest"):
        with pytest.raises(ValueError, match="SHA-256"):
            make_plan(**{field: "not-a-digest"})


def test_rejects_empty_or_duplicate_conditions():
    with pytest.raises(ValueError, match="must not be empty"):
        make_plan(preconditions=[])
    with pytest.raises(ValueError, match="unique"):
        make_plan(postconditions=["same", "same"])


def test_rejects_self_dependency_and_duplicate_dependencies():
    with pytest.raises(ValueError, match="depend on itself"):
        make_plan(dependencies=["plan-001"])
    with pytest.raises(ValueError, match="unique"):
        make_plan(dependencies=["prereq", "prereq"])


@pytest.mark.parametrize("budget", [
    {},
    {"time_seconds": 1, "max_operations": 1},
    {"time_seconds": 0, "max_operations": 1, "max_memory_mb": 1},
    {"time_seconds": True, "max_operations": 1, "max_memory_mb": 1},
    {"time_seconds": 1.5, "max_operations": 1, "max_memory_mb": 1},
])
def test_rejects_incomplete_or_nonpositive_resource_budgets(budget):
    with pytest.raises(ValueError, match="resource_budget"):
        make_plan(resource_budget=budget)


def test_rejects_unknown_risk_levels():
    with pytest.raises(ValueError, match="risk_level"):
        make_plan(risk_level="UNBOUNDED")


def test_rejects_attempt_to_smuggle_execution_authority():
    plan = make_plan()
    plan["execution"] = "AUTHORIZED"
    assert not verify_plan_integrity(plan)
    assert any("execution" in error for error in validate_transformation_plan(plan))


def test_rejects_authorization_or_assurance_promotion():
    plan = make_plan()
    plan["authorization"]["status"] = "APPROVED"
    plan["plan_digest"] = hashlib.sha256(json.dumps(
        {key: value for key, value in plan.items() if key != "plan_digest"},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    ).encode()).hexdigest()
    errors = validate_transformation_plan(plan)
    assert any("authorization" in error for error in errors)


def test_rejects_unknown_fields_and_wrong_schema():
    plan = make_plan()
    plan["extra"] = "not-in-contract"
    assert any("versioned contract" in error for error in validate_transformation_plan(plan))
    wrong = make_plan()
    wrong["schema"] = "imia.tga.transformation-plan.v0"
    assert any("schema" in error for error in validate_transformation_plan(wrong))
