import copy
import json

import pytest

from imia.remetheon_formalization import (
    INTAKE_SCHEMA, PLAN_SCHEMA, build_formalization_plan,
)


def _intake():
    return {
        "schema": INTAKE_SCHEMA,
        "proof_registry_mutated": False,
        "formal_verification_performed": False,
        "claims_promoted": False,
        "packets": [{
            "track": "P-versus-NP",
            "claim": {
                "id": "remetheon-claim:PNP:abc123",
                "statement": "OPEN RESEARCH QUESTION: a proposed conditional lemma.",
                "status": "PROPOSED",
                "provenance": [json.dumps({"route_id": "PNP.ROUTE.1", "claim_ref": "PNP.CLAIM.1"})],
            },
            "assumption": {
                "statement": "Assume a finite encoding and a stated size bound.",
                "status": "ACTIVE",
            },
            "research_context": {
                "quantifier_scope_to_review": "For every input of the specified length.",
                "unresolved_global_bridge": "The candidate does not imply the general P versus NP statement.",
                "next_human_action": "Expert to check quantifier scope and non-circularity.",
            },
            "acceptance": {
                "formal_check_status": "FORMAL_CHECK_NOT_RUN",
                "automatic_promotion": False,
                "millennium_problem_solved": False,
            },
        }],
    }


def test_builds_review_gated_task_without_generating_lean_or_promoting():
    plan = build_formalization_plan(_intake())
    assert plan["schema"] == PLAN_SCHEMA
    assert plan["status"] == "PLANNING_ONLY"
    task = plan["tasks"][0]
    assert task["status"] == "DRAFT_REQUIRES_HUMAN_SPECIFICATION"
    assert task["source_traceable_claim_ref"] == "PNP.CLAIM.1"
    assert task["source_route_id"] == "PNP.ROUTE.1"
    assert task["lean_source_generated"] is False
    assert task["kernel_check_status"] == "NOT_RUN"
    assert task["proof_registry_write"] is False
    assert task["claim_promotion"] is False
    assert task["millennium_problem_solved"] is False
    assert "Assume a finite encoding" in task["assumptions_verbatim"]


@pytest.mark.parametrize("field,value", [
    ("proof_registry_mutated", True),
    ("formal_verification_performed", True),
    ("claims_promoted", True),
])
def test_rejects_intake_that_claims_forbidden_state(field, value):
    intake = _intake()
    intake[field] = value
    with pytest.raises(ValueError):
        build_formalization_plan(intake)


def test_rejects_non_proposed_or_prechecked_claim():
    intake = _intake()
    intake["packets"][0]["claim"]["status"] = "SUPPORTED"
    with pytest.raises(ValueError):
        build_formalization_plan(intake)
    intake = _intake()
    intake["packets"][0]["acceptance"]["formal_check_status"] = "PASSED"
    with pytest.raises(ValueError):
        build_formalization_plan(intake)


def test_rejects_duplicate_claim_ids():
    intake = _intake()
    intake["packets"].append(copy.deepcopy(intake["packets"][0]))
    with pytest.raises(ValueError):
        build_formalization_plan(intake)
