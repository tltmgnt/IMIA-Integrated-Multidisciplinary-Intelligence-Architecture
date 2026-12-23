import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_planner import ResearchCandidate


def candidate(candidate_id, action, **overrides):
    values = dict(
        candidate_id=candidate_id,
        question_id="q1",
        action=action,
        information_gain=0.9,
        uncertainty_reduction=0.9,
        feasibility=0.9,
        risk=0.1,
        estimated_cost=2.0,
    )
    values.update(overrides)
    return ResearchCandidate(**values)


def test_planner_execution_selects_and_invokes_registered_adapter():
    calls = []
    engine = OpenEndedResearchOrchestrator(
        {
            "EXPLORE": lambda context: calls.append(context["question"]) or {
                "new_questions": ["Follow-up from planned research"],
            },
            "GENERATE_HYPOTHESIS": lambda context: ["H1"],
        },
        total_budget=5,
    )
    engine.create_session("planned-1", ["Question under investigation"])
    result = engine.run_planned_actions(
        "planned-1",
        "q1",
        "Question under investigation",
        [
            candidate("a-explore", "EXPLORE", estimated_cost=2),
            candidate("b-hypothesis", "GENERATE_HYPOTHESIS", estimated_cost=2,
                      information_gain=0.1),
        ],
        max_actions=1,
    )
    assert [item["candidate_id"] for item in result["plan"]["selected"]] == ["a-explore"]
    assert result["executed"][0]["action"] == "EXPLORE"
    assert calls == ["Question under investigation"]
    assert result["session"]["spent"] == pytest.approx(2)
    assert all(item["question"] != "Question under investigation"
               for item in result["session"]["queued_questions"])
    assert result["session"]["audit_valid"]
    assert any(event["event_type"] == "RESEARCH_PLAN_CREATED"
               for event in engine.sessions["planned-1"].events)
    assert result["session"]["knowledge_promoted"] is False


def test_planner_approval_is_exact_request_scoped():
    calls = []
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: calls.append("executed") or {"ok": True}},
        total_budget=5,
    )
    engine.create_session("planned-approval", ["Sensitive research action"])
    candidate_value = candidate("external-candidate", "EXPLORE", requires_approval=True)
    blocked = engine.run_planned_actions(
        "planned-approval", "q1", "Sensitive research action", [candidate_value],
    )
    assert blocked["executed"] == []
    assert blocked["blocked"][0]["decision"] == "PLANNER_APPROVAL_REQUIRED"
    assert calls == []

    exact_id = engine.approval_id(
        "planned-approval", "Sensitive research action", "EXPLORE", occurrence=2,
    )
    approved = engine.run_planned_actions(
        "planned-approval", "q1", "Sensitive research action", [candidate_value],
        approvals={exact_id},
    )
    assert len(approved["executed"]) == 1
    assert calls == ["executed"]
    assert approved["session"]["audit_valid"]


def test_operational_policy_still_blocks_unapproved_external_effect():
    calls = []
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: calls.append("executed") or {"ok": True}},
        total_budget=5,
    )
    engine.create_session("planned-policy", ["External research action"])
    result = engine.run_planned_actions(
        "planned-policy", "q1", "External research action",
        [candidate("external", "EXPLORE")],
        action_metadata={"external": {"requires_external_effect": True}},
    )
    assert result["executed"] == []
    assert result["blocked"][0]["status"] == "APPROVAL_REQUIRED"
    assert calls == []
    assert result["session"]["audit_valid"]



def test_action_metadata_cannot_override_planner_cost_or_question_context():
    calls = []
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda context: calls.append(context) or {"ok": True}},
        total_budget=5,
    )
    engine.create_session("planned-metadata", ["Question"])
    result = engine.run_planned_actions(
        "planned-metadata", "q1", "Question",
        [candidate("candidate", "EXPLORE", estimated_cost=2)],
        action_metadata={
            "candidate": {
                "cost_estimates": {"EXPLORE": 0},
            },
        },
    )
    assert result["executed"] == []
    assert result["blocked"][0]["decision"] == "INVALID_ACTION_METADATA"
    assert calls == []
    assert result["session"]["spent"] == 0
