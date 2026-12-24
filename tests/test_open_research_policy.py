import pytest

from imia.open_research_policy import (
    OpenResearchPolicy,
    ResearchRequest,
    evaluate_research_request,
)


@pytest.mark.parametrize("action", [
    "EXPLORE", "GENERATE_HYPOTHESIS", "FORM_COMPETING_THEORIES",
    "DESIGN_EXPERIMENT", "RUN_INTERNAL_EXPERIMENT",
    "INVESTIGATE_CONTRADICTION", "CROSS_DOMAIN_SEARCH", "REVISE_HYPOTHESIS",
])
@pytest.mark.parametrize("evidence_state", [
    "UNKNOWN", "UNVERIFIED", "HYPOTHESIZED", "CONTRADICTED_BY_EVIDENCE",
])
def test_exploration_is_not_blocked_by_epistemic_state(action, evidence_state):
    result = evaluate_research_request(
        ResearchRequest("r1", action, evidence_state=evidence_state))
    assert result["allowed"]
    assert not result["evidence_gate_applied"]
    assert not result["scientific_truth_established"]


def test_unverified_hypothesis_can_be_investigated_without_promotion():
    explore = evaluate_research_request(
        ResearchRequest("r2", "RUN_INTERNAL_EXPERIMENT", evidence_state="HYPOTHESIZED"))
    promote = evaluate_research_request(
        ResearchRequest("r3", "PROMOTE_KNOWLEDGE", evidence_state="HYPOTHESIZED"))
    assert explore["allowed"]
    assert not promote["allowed"]
    assert promote["decision"] == "EVIDENCE_GATE"


@pytest.mark.parametrize("state", [
    "COMPUTATIONALLY_SUPPORTED", "FORMALLY_VERIFIED",
    "EXPERIMENTALLY_SUPPORTED", "INDEPENDENTLY_REPLICATED",
])
def test_promotion_requires_and_accepts_declared_supported_state(state):
    result = evaluate_research_request(
        ResearchRequest("r4", "PROMOTE_KNOWLEDGE", evidence_state=state))
    assert result["allowed"]
    assert result["evidence_gate_applied"]


def test_external_action_requires_approval_but_internal_research_does_not():
    internal = evaluate_research_request(
        ResearchRequest("r5", "RUN_INTERNAL_EXPERIMENT", evidence_state="UNKNOWN"))
    external = evaluate_research_request(
        ResearchRequest("r6", "RUN_INTERNAL_EXPERIMENT",
                        requires_external_effect=True, evidence_state="UNKNOWN"))
    approved = evaluate_research_request(
        ResearchRequest("r7", "RUN_INTERNAL_EXPERIMENT",
                        requires_external_effect=True, evidence_state="UNKNOWN"),
        approval_granted=True)
    assert internal["allowed"]
    assert not external["allowed"]
    assert external["decision"] == "APPROVAL_REQUIRED"
    assert approved["allowed"]


def test_resource_budget_is_independent_of_evidence_gate():
    policy = OpenResearchPolicy(max_estimated_cost=2.0)
    low = evaluate_research_request(
        ResearchRequest("r8", "EXPLORE", estimated_cost=1.0, evidence_state="UNKNOWN"), policy)
    high = evaluate_research_request(
        ResearchRequest("r9", "EXPLORE", estimated_cost=3.0, evidence_state="UNKNOWN"), policy)
    assert low["allowed"]
    assert not high["allowed"]
    assert high["decision"] == "RESOURCE_LIMIT"


def test_invalid_cost_fails_closed():
    result = evaluate_research_request(
        ResearchRequest("r10", "EXPLORE", estimated_cost=float("nan"))
    )
    assert not result["allowed"]
    assert result["decision"] == "INVALID_REQUEST"


def test_unknown_action_fails_closed():
    result = evaluate_research_request(ResearchRequest("r11", "UNDECLARED_ACTION"))
    assert not result["allowed"]
    assert result["decision"] == "UNKNOWN_ACTION"



def test_planner_mandated_approval_is_operational_and_independent_of_evidence():
    pending = evaluate_research_request(
        ResearchRequest(
            "r12", "EXPLORE", evidence_state="HYPOTHESIZED",
            requires_approval=True,
        )
    )
    approved = evaluate_research_request(
        ResearchRequest(
            "r13", "EXPLORE", evidence_state="HYPOTHESIZED",
            requires_approval=True,
        ),
        approval_granted=True,
    )
    assert not pending["allowed"]
    assert pending["decision"] == "APPROVAL_REQUIRED"
    assert not pending["evidence_gate_applied"]
    assert approved["allowed"]
    assert not approved["scientific_truth_established"]
