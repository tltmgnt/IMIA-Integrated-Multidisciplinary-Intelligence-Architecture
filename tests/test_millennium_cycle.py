from copy import deepcopy

import pytest

from imia.millennium_cycle import (
    DELIVERABLES,
    TRACKS,
    research_cycle_plan,
    validate_research_cycle_plan,
)
from imia.millennium import list_problems


def test_cycle_plan_covers_all_six_campaigns_and_three_tracks():
    plan = research_cycle_plan("cycle-test-001")
    assert [item["id"] for item in plan["tracks"]] == [
        "mathematical_discovery",
        "verification_engineering",
        "researchos_governance",
    ]
    assert len(plan["campaigns"]) == 6
    assert len(plan["deliverables"]) == 7
    assert len(plan["tracks"]) == len(TRACKS)
    assert len(plan["deliverables"]) == len(DELIVERABLES)
    assert [item["problem"]["id"] for item in plan["campaigns"]] == [
        problem.id for problem in list_problems()
    ]


def test_every_campaign_has_two_distinct_unbounded_routes_and_bridge():
    plan = research_cycle_plan("cycle-test-002")
    for campaign in plan["campaigns"]:
        assert len(campaign["routes"]) >= 2
        assert len({route["id"] for route in campaign["routes"]}) >= 2
        assert all(route["bridge"].strip() for route in campaign["routes"])
        assert all(route["falsification"].strip() for route in campaign["routes"])
        assert campaign["solution_claim"] is False


def test_p_vs_np_keeps_both_opposing_research_directions():
    plan = research_cycle_plan("cycle-test-003")
    campaign = next(item for item in plan["campaigns"] if item["problem"]["id"] == "p-vs-np")
    approaches = {route["approach"] for route in campaign["routes"]}
    assert "P = NP route: uniform polynomial-time construction" in approaches
    assert "P != NP route: general lower bounds and barrier-aware methods" in approaches


def test_finite_execution_budget_does_not_narrow_mathematical_scope():
    plan = research_cycle_plan(
        "cycle-test-004", total_execution_budget=900, per_problem_budget=150
    )
    assert plan["execution_policy"]["scope_is_not_budget_limited"] is True
    assert all("UNRESTRICTED_TARGET" in item["mathematical_scope"] for item in plan["campaigns"])
    assert plan["execution_policy"]["total_execution_budget"] == 900


def test_invalid_budgets_and_cycle_id_fail_closed():
    with pytest.raises(ValueError):
        research_cycle_plan("")
    with pytest.raises(ValueError):
        research_cycle_plan("cycle", total_execution_budget=10, per_problem_budget=2)
    with pytest.raises(ValueError):
        research_cycle_plan("cycle", per_problem_budget=0)


def test_validator_rejects_scope_restriction_or_claim_promotion():
    plan = research_cycle_plan("cycle-test-005")
    changed = deepcopy(plan)
    changed["campaigns"][0]["mathematical_scope"] = "FINITE_ONLY"
    changed["solution_claim"] = True
    errors = validate_research_cycle_plan(changed)
    assert any("scope" in error for error in errors)
    assert any("solution_claim" in error for error in errors)


def test_validator_rejects_missing_bridge_and_duplicate_routes():
    plan = research_cycle_plan("cycle-test-006")
    changed = deepcopy(plan)
    changed["campaigns"][0]["routes"][0]["bridge"] = ""
    changed["campaigns"][0]["routes"][1]["id"] = changed["campaigns"][0]["routes"][0]["id"]
    errors = validate_research_cycle_plan(changed)
    assert any("distinct routes" in error for error in errors)
    assert any("missing bridge" in error for error in errors)
