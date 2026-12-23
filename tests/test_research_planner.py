import pytest

from imia.research_planner import ResearchCandidate, plan_research_actions


def candidate(cid, **overrides):
    values = dict(
        candidate_id=cid, question_id="q1", action="FORM_COMPETING_THEORIES",
        information_gain=0.9, uncertainty_reduction=0.8,
        feasibility=0.9, risk=0.1, estimated_cost=2.0,
    )
    values.update(overrides)
    return ResearchCandidate(**values)


def test_planner_ranks_deterministically_and_does_not_execute():
    result = plan_research_actions(
        [candidate("lower", information_gain=0.2),
         candidate("higher", information_gain=0.95)],
        available_budget=10,
    )
    assert [item["candidate_id"] for item in result["selected"]] == ["higher", "lower"]
    assert result["selection_is_execution"] is False
    assert result["knowledge_promoted"] is False
    assert result["scientific_truth_established"] is False


def test_cumulative_budget_is_never_exceeded():
    result = plan_research_actions(
        [candidate("a", estimated_cost=6, information_gain=1.0), candidate("b", estimated_cost=5, information_gain=0.8)],
        available_budget=10,
    )
    assert [item["candidate_id"] for item in result["selected"]] == ["a"]
    assert result["total_selected_cost"] == 6
    assert result["remaining_budget"] == 4
    assert result["rejected"][0]["reasons"] == ["CUMULATIVE_BUDGET_LIMIT"]


def test_planner_excludes_resolved_risky_and_individually_over_budget():
    result = plan_research_actions(
        [candidate("resolved", unresolved=False), candidate("risky", risk=0.99),
         candidate("costly", estimated_cost=11)],
        available_budget=10,
    )
    assert result["selected"] == []
    assert len(result["rejected"]) == 3


def test_approval_required_is_proposed_not_authorized():
    result = plan_research_actions(
        [candidate("approval", requires_approval=True)], available_budget=10,
    )
    assert result["selected"][0]["selection_status"] == "PROPOSED_REQUIRES_APPROVAL"
    assert result["approval_granted"] is False


def test_stable_tie_break_and_max_actions():
    result = plan_research_actions(
        [candidate("z"), candidate("a"), candidate("m")],
        available_budget=20, max_actions=2,
    )
    assert [item["candidate_id"] for item in result["selected"]] == ["a", "m"]
    assert result["selected_count"] == 2
    assert any("MAX_ACTIONS_LIMIT" in item["reasons"] for item in result["rejected"])


@pytest.mark.parametrize("kwargs", [
    {"available_budget": -1}, {"available_budget": float("nan")},
    {"max_actions": 0}, {"max_risk": 1.1},
])
def test_invalid_configuration_fails_closed(kwargs):
    config = {"available_budget": 10}
    config.update(kwargs)
    with pytest.raises(ValueError):
        plan_research_actions([], **config)


def test_invalid_candidate_fails_closed():
    with pytest.raises(ValueError, match="invalid candidate"):
        plan_research_actions([candidate("bad", feasibility=1.5)], available_budget=10)


def test_duplicate_ids_fail_closed():
    with pytest.raises(ValueError, match="unique"):
        plan_research_actions([candidate("same"), candidate("same")], available_budget=10)


def test_zero_budget_only_selects_zero_cost():
    result = plan_research_actions(
        [candidate("free", estimated_cost=0), candidate("paid", estimated_cost=1)],
        available_budget=0,
    )
    assert [item["candidate_id"] for item in result["selected"]] == ["free"]
    assert result["rejected"][0]["candidate_id"] == "paid"


def test_non_registered_action_fails_closed():
    with pytest.raises(ValueError, match="registered exploratory"):
        plan_research_actions([candidate("bad", action="PROMOTE_KNOWLEDGE")],
                              available_budget=10)
