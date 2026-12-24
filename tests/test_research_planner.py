import pytest

from imia.research_planner import (
    ResearchCandidate,
    plan_research_actions,
)


def candidate(cid, **overrides):
    values = {
        "candidate_id": cid, "question_id": "q1", "action": "EXPLORE",
        "information_gain": 0.9, "uncertainty_reduction": 0.8,
        "feasibility": 0.9, "risk": 0.1, "estimated_cost": 2.0,
    }
    values.update(overrides)
    return ResearchCandidate(**values)


def test_planner_ranks_by_expected_value_and_is_deterministic():
    result = plan_research_actions(
        [candidate("lower", information_gain=0.2),
         candidate("higher", information_gain=0.95)],
        available_budget=10,
    )
    assert [x["candidate_id"] for x in result["selected"]] == ["higher", "lower"]
    assert result["selection_is_execution"] is False
    assert result["knowledge_promoted"] is False


def test_planner_excludes_resolved_high_risk_and_over_budget_actions():
    result = plan_research_actions(
        [candidate("resolved", unresolved=False),
         candidate("risky", risk=0.99),
         candidate("costly", estimated_cost=11)],
        available_budget=10, max_risk=0.8,
    )
    assert result["selected"] == []
    assert len(result["rejected"]) == 3


def test_planner_marks_approval_required_without_granting_approval():
    result = plan_research_actions(
        [candidate("external", requires_approval=True)], available_budget=10,
    )
    item = result["selected"][0]
    assert item["selection_status"] == "PROPOSED_REQUIRES_APPROVAL"
    assert item["requires_approval"] is True
    assert result["approval_granted"] is False


def test_planner_uses_stable_candidate_id_tie_break():
    result = plan_research_actions(
        [candidate("z"), candidate("a")], available_budget=10,
    )
    assert [x["candidate_id"] for x in result["selected"]] == ["a", "z"]


def test_planner_respects_max_actions():
    result = plan_research_actions(
        [candidate(str(i)) for i in range(4)],
        available_budget=10, max_actions=2,
    )
    assert result["selected_count"] == 2


@pytest.mark.parametrize("kwargs", [
    {"available_budget": -1},
    {"available_budget": float("nan")},
    {"max_actions": 0},
    {"max_risk": 1.1},
])
def test_invalid_planner_configuration_fails_closed(kwargs):
    config = {"available_budget": 10}
    config.update(kwargs)
    with pytest.raises(ValueError):
        plan_research_actions([], **config)


def test_invalid_candidate_is_reported_not_executed():
    result = plan_research_actions(
        [candidate("bad", feasibility=1.5)], available_budget=10,
    )
    assert result["selected"] == []
    assert result["rejected"][0]["decision"] == "INVALID_CANDIDATE"


def test_duplicate_candidate_ids_are_rejected():
    with pytest.raises(ValueError, match="unique"):
        plan_research_actions([candidate("same"), candidate("same")],
                              available_budget=10)


def test_zero_budget_only_allows_zero_cost_candidates():
    result = plan_research_actions(
        [candidate("free", estimated_cost=0),
         candidate("paid", estimated_cost=1)],
        available_budget=0,
    )
    assert [x["candidate_id"] for x in result["selected"]] == ["free"]
    assert result["rejected"][0]["candidate_id"] == "paid"


def test_non_exploratory_action_is_rejected():
    result = plan_research_actions(
        [candidate("promotion", action="PROMOTE_KNOWLEDGE")],
        available_budget=10,
    )
    assert result["selected"] == []
    assert result["rejected"][0]["decision"] == "INVALID_CANDIDATE"



def test_planner_enforces_cumulative_budget_after_ranking():
    result = plan_research_actions(
        [candidate("a", estimated_cost=2), candidate("b", estimated_cost=2),
         candidate("c", estimated_cost=2)],
        available_budget=3,
        max_actions=5,
    )
    assert [item["candidate_id"] for item in result["selected"]] == ["a"]
    assert result["total_selected_cost"] == 2
    assert result["total_selected_cost"] <= result["available_budget"]
    assert any(
        item["candidate_id"] == "b"
        and "CUMULATIVE_BUDGET_LIMIT" in item["reasons"]
        for item in result["rejected"]
    )


def test_malformed_unhashable_action_is_reported_as_invalid_candidate():
    result = plan_research_actions(
        [candidate("bad-action", action=["EXPLORE"])],
        available_budget=10,
    )
    assert result["selected"] == []
    assert result["rejected"][0]["decision"] == "INVALID_CANDIDATE"


def test_malformed_unhashable_candidate_id_is_reported_not_raised():
    result = plan_research_actions(
        [candidate(["not", "hashable"])],
        available_budget=10,
    )
    assert result["selected"] == []
    assert result["rejected"][0]["decision"] == "INVALID_CANDIDATE"



def test_human_approved_priority_adjustment_changes_future_candidate_order():
    candidates = [
        ResearchCandidate(
            candidate_id="lower-base", question_id="q1", action="EXPLORE",
            information_gain=0.6, uncertainty_reduction=0.6, feasibility=0.6,
            risk=0.1, estimated_cost=1,
        ),
        ResearchCandidate(
            candidate_id="higher-base", question_id="q1", action="DESIGN_EXPERIMENT",
            information_gain=0.7, uncertainty_reduction=0.7, feasibility=0.7,
            risk=0.1, estimated_cost=1,
        ),
    ]
    baseline = plan_research_actions(candidates, available_budget=10)
    adjusted = plan_research_actions(
        candidates, available_budget=10,
        approved_priority_overrides={"EXPLORE": 0.25},
    )
    assert baseline["selected"][0]["action"] == "DESIGN_EXPERIMENT"
    assert adjusted["selected"][0]["action"] == "EXPLORE"
    assert adjusted["selected"][0]["score_components"]["approved_priority_adjustment"] == 0.25
    assert adjusted["approved_priority_overrides"] == {"EXPLORE": 0.25}


def test_planner_rejects_unapproved_priority_override_values_outside_contract():
    candidates = [
        ResearchCandidate(
            candidate_id="candidate-1", question_id="q1", action="EXPLORE",
            information_gain=0.5, uncertainty_reduction=0.5, feasibility=0.5,
            risk=0.1, estimated_cost=1,
        )
    ]
    with pytest.raises(ValueError, match="between -0.25 and 0.25"):
        plan_research_actions(
            candidates, available_budget=10,
            approved_priority_overrides={"EXPLORE": 0.5},
        )
    with pytest.raises(ValueError, match="registered actions"):
        plan_research_actions(
            candidates, available_budget=10,
            approved_priority_overrides={"UNREGISTERED": 0.1},
        )
