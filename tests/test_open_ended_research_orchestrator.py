import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.open_research_policy import OpenResearchPolicy


def test_open_ended_loop_calls_registered_adapters_and_expands_questions():
    calls = []

    def adapter(name, output):
        def run(context):
            calls.append((name, context["question"]))
            return output(context) if callable(output) else output
        return run

    engine = OpenEndedResearchOrchestrator({
        "EXPLORE": adapter("EXPLORE", {"search_plan": "broad"}),
        "GENERATE_HYPOTHESIS": adapter("GENERATE_HYPOTHESIS", ["H1", "H2"]),
        "FORM_COMPETING_THEORIES": adapter("FORM_COMPETING_THEORIES", ["T1", "T2"]),
        "DESIGN_EXPERIMENT": adapter("DESIGN_EXPERIMENT", {"protocol": "sim"}),
        "RUN_INTERNAL_EXPERIMENT": adapter(
            "RUN_INTERNAL_EXPERIMENT",
            {"outcome": "negative", "new_questions": ["Why did it fail?"]},
        ),
        "INVESTIGATE_CONTRADICTION": adapter(
            "INVESTIGATE_CONTRADICTION", {"contradictions": ["C1"]},
        ),
        "CROSS_DOMAIN_SEARCH": adapter(
            "CROSS_DOMAIN_SEARCH", {"unexplored_questions": ["Does domain B differ?"]},
        ),
        "REVISE_HYPOTHESIS": adapter(
            "REVISE_HYPOTHESIS", {"follow_up_questions": ["Could H2 explain this?"]},
        ),
    }, total_budget=30, max_questions=8)
    engine.create_session("s1", ["Question A"])
    result = engine.run("s1", max_cycles=1)
    assert result["processed_questions"] == ["Question A"]
    # A contradiction description is retained as a result, not misclassified as a question.
    assert len(result["queued_questions"]) == 3
    assert any(x["record_type"] == "EXPERIMENT_RESULT" for x in result["results"])
    assert any(x["record_type"] == "CONTRADICTION_INVESTIGATION" for x in result["results"])
    assert result["audit_valid"]
    assert result["knowledge_promoted"] is False
    assert len(calls) == 8


def test_missing_adapter_is_reported_not_fabricated():
    engine = OpenEndedResearchOrchestrator({}, total_budget=10)
    engine.create_session("s2", ["Question"])
    result = engine.run("s2")
    assert result["state"] == "EXHAUSTED"
    assert result["results"] == []
    assert result["audit_valid"]


def test_resource_budget_blocks_actions_and_retains_spend():
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: {"ok": True},
         "GENERATE_HYPOTHESIS": lambda _: ["H"]},
        policy=OpenResearchPolicy(max_estimated_cost=10), total_budget=1,
    )
    engine.create_session("s3", ["Question"])
    engine.sessions["s3"].queue[0]["cost_estimates"] = {
        "EXPLORE": 0.75, "GENERATE_HYPOTHESIS": 0.75,
    }
    result = engine.run("s3")
    assert result["spent"] == pytest.approx(0.75)
    assert result["remaining"] == pytest.approx(0.25)
    assert result["audit_valid"]


def test_adapter_failure_is_retained_as_negative_execution_record():
    def fail(_):
        raise RuntimeError("simulation diverged")

    engine = OpenEndedResearchOrchestrator({"EXPLORE": fail}, total_budget=10)
    engine.create_session("s4", ["Question"])
    result = engine.run("s4")
    assert result["results"][0]["record_type"] == "FAILED_EXPERIMENT_OR_ADAPTER"
    assert "simulation diverged" in result["results"][0]["output"]["error"]
    assert result["audit_valid"]


def test_approval_gate_blocks_consequential_action_without_approval():
    engine = OpenEndedResearchOrchestrator({
        "EXPLORE": lambda _: {"requires_external_effect": True},
    }, total_budget=10)
    engine.create_session("s5", ["Question"])
    engine.sessions["s5"].queue[0]["requires_external_effect"] = True
    result = engine.run("s5")
    assert result["results"] == []
    assert any(event["event_type"] == "ACTION_BLOCKED"
               for event in engine.sessions["s5"].events)


def test_approval_is_request_scoped_and_action_name_is_not_authority():
    engine = OpenEndedResearchOrchestrator({
        "EXPLORE": lambda _: {"approved_external_step": True},
    }, total_budget=10)
    engine.create_session("s5a", ["Question"])
    engine.sessions["s5a"].queue[0]["requires_external_effect"] = True

    blocked = engine.run("s5a", approvals={"EXPLORE"})
    assert blocked["results"] == []
    assert any(event["event_type"] == "ACTION_BLOCKED"
               for event in engine.sessions["s5a"].events)
    assert not any(event["event_type"] == "ACTION_EXECUTED"
                   for event in engine.sessions["s5a"].events)

    engine.create_session("s5b", ["Question"])
    engine.sessions["s5b"].queue[0]["requires_external_effect"] = True
    exact_id = engine.approval_id("s5b", "Question", "EXPLORE")
    allowed = engine.run("s5b", approvals={exact_id})
    assert any(event["event_type"] == "ACTION_EXECUTED"
               and event["payload"]["action"] == "EXPLORE"
               for event in engine.sessions["s5b"].events)
    assert allowed["audit_valid"]


def test_invalid_follow_up_output_is_ignored_and_duplicate_questions_deduplicated():
    engine = OpenEndedResearchOrchestrator({
        "EXPLORE": lambda _: {"new_questions": ["Q2", "Q2", "", None]},
    }, total_budget=10)
    engine.create_session("s6", ["Q1"])
    result = engine.run("s6", max_cycles=1)
    assert [item["question"] for item in result["queued_questions"]] == ["Q2"]
    assert result["audit_valid"]


def test_session_can_resume_queued_research():
    engine = OpenEndedResearchOrchestrator({
        "EXPLORE": lambda c: {"new_questions": ["Q2"]} if c["question"] == "Q1" else {},
    }, total_budget=10, max_questions=10)
    engine.create_session("s7", ["Q1"])
    first = engine.run("s7", max_cycles=1)
    assert first["state"] == "PAUSED"
    second = engine.run("s7", max_cycles=1)
    assert second["processed_questions"] == ["Q1", "Q2"]
    assert second["state"] == "EXHAUSTED"


def test_new_evidence_reopens_completed_question():
    engine = OpenEndedResearchOrchestrator({
        "EXPLORE": lambda context: {"reopened": context.get("origin") == "NEW_EVIDENCE"},
    }, total_budget=10)
    engine.create_session("s8", ["Question"])
    first = engine.run("s8")
    assert first["state"] == "EXHAUSTED"
    reopened = engine.reopen_question(
        "s8", "Question", reason="new contradictory observation",
        evidence_ref="evidence:revision-2",
    )
    assert reopened["queued"] is True
    second = engine.run("s8")
    assert second["processed_questions"] == ["Question", "Question"]
    assert second["state"] == "EXHAUSTED"
    assert any(event["event_type"] == "QUESTION_REOPENED_BY_NEW_EVIDENCE"
               for event in engine.sessions["s8"].events)
    assert second["audit_valid"]


def test_audit_events_are_immutable_snapshots_of_context():
    engine = OpenEndedResearchOrchestrator({
        "EXPLORE": lambda context: {"new_questions": ["Q2"]},
        "GENERATE_HYPOTHESIS": lambda context: ["H1"],
    })
    engine.create_session("audit", ["Q1"])
    result = engine.run("audit", max_cycles=1)
    assert result["audit_valid"]
    selected = next(event for event in engine.sessions["audit"].events
                    if event["event_type"] == "QUESTION_SELECTED")
    assert "exploration" not in selected["payload"]
    assert "hypotheses" not in selected["payload"]


def test_question_limit_is_explicit_and_can_be_extended():
    engine = OpenEndedResearchOrchestrator({
        "EXPLORE": lambda context: (
            {"new_questions": ["Q1 next"]} if context["question"] == "Q1" else {}
        ),
    }, max_questions=1)
    engine.create_session("limit", ["Q1"])
    limited = engine.run("limit")
    assert limited["state"] == "LIMIT_REACHED"
    assert len(limited["queued_questions"]) == 1
    extended = engine.extend_session_limit("limit", 3)
    assert extended["state"] == "PAUSED"
    completed = engine.run("limit")
    assert completed["state"] == "EXHAUSTED"
    assert completed["audit_valid"]


def test_invalid_cost_metadata_is_recorded_without_calling_adapter():
    calls = []
    engine = OpenEndedResearchOrchestrator({
        "EXPLORE": lambda context: calls.append(context) or {},
    })
    engine.create_session("bad-cost", ["Q"])
    engine.sessions["bad-cost"].queue[0]["cost_estimates"] = []
    result = engine.run("bad-cost")
    assert calls == []
    assert any(event["event_type"] == "INVALID_COST_ESTIMATE"
               for event in engine.sessions["bad-cost"].events)
    assert result["audit_valid"]



def test_research_planner_selects_optional_stages_and_retains_decision_rationale():
    calls = []
    engine = OpenEndedResearchOrchestrator({
        "EXPLORE": lambda context: {"search": "completed"},
        "GENERATE_HYPOTHESIS": lambda context: ["H1"],
        "FORM_COMPETING_THEORIES": lambda context: calls.append("theories") or ["T1"],
        "DESIGN_EXPERIMENT": lambda context: calls.append("design") or {"protocol": "P"},
    }, total_budget=5)
    engine.create_session("planned", ["Question"])
    engine.sessions["planned"].queue[0]["research_candidates"] = [
        {
            "candidate_id": "theories", "question_id": "Question",
            "action": "FORM_COMPETING_THEORIES", "information_gain": 0.9,
            "uncertainty_reduction": 0.9, "feasibility": 0.9,
            "risk": 0.1, "estimated_cost": 1.0,
        },
    ]
    result = engine.run("planned")
    assert calls == ["theories"]
    plan_event = next(event for event in engine.sessions["planned"].events
                      if event["event_type"] == "RESEARCH_ACTION_PLAN_CREATED")
    assert plan_event["payload"]["plan"]["selected"][0]["action"] == "FORM_COMPETING_THEORIES"
    assert result["audit_valid"]


def test_planner_requires_exact_operational_approval_for_flagged_candidate():
    def make_engine(session_id):
        engine = OpenEndedResearchOrchestrator({
            "EXPLORE": lambda context: {},
            "GENERATE_HYPOTHESIS": lambda context: ["H1"],
            "FORM_COMPETING_THEORIES": lambda context: ["T1"],
        }, total_budget=5)
        engine.create_session(session_id, ["Question"])
        engine.sessions[session_id].queue[0]["research_candidates"] = [{
            "candidate_id": "approval", "question_id": "Question",
            "action": "FORM_COMPETING_THEORIES", "information_gain": 0.9,
            "uncertainty_reduction": 0.9, "feasibility": 0.9,
            "risk": 0.1, "estimated_cost": 1.0, "requires_approval": True,
        }]
        return engine

    blocked_engine = make_engine("approval-blocked")
    blocked = blocked_engine.run("approval-blocked")
    assert any(event["event_type"] == "ACTION_BLOCKED"
               and event["payload"]["action"] == "FORM_COMPETING_THEORIES"
               for event in blocked_engine.sessions["approval-blocked"].events)
    assert blocked["audit_valid"]

    approved_engine = make_engine("approval-granted")
    exact_id = approved_engine.approval_id(
        "approval-granted", "Question", "FORM_COMPETING_THEORIES"
    )
    approved = approved_engine.run("approval-granted", approvals={exact_id})
    assert any(event["event_type"] == "ACTION_EXECUTED"
               and event["payload"]["action"] == "FORM_COMPETING_THEORIES"
               for event in approved_engine.sessions["approval-granted"].events)
    assert approved["audit_valid"]


def test_planner_cost_estimate_is_the_execution_cost_and_plan_is_fail_closed():
    calls = []
    engine = OpenEndedResearchOrchestrator({
        "EXPLORE": lambda context: {},
        "GENERATE_HYPOTHESIS": lambda context: ["H1"],
        "FORM_COMPETING_THEORIES": lambda context: calls.append(True) or ["T1"],
    }, total_budget=2)
    engine.create_session("cost-match", ["Question"])
    engine.sessions["cost-match"].queue[0]["research_candidates"] = [{
        "candidate_id": "theories", "question_id": "Question",
        "action": "FORM_COMPETING_THEORIES", "information_gain": 0.9,
        "uncertainty_reduction": 0.9, "feasibility": 0.9,
        "risk": 0.1, "estimated_cost": 1.0,
    }]
    engine.sessions["cost-match"].queue[0]["cost_estimates"] = {
        "FORM_COMPETING_THEORIES": 2.0,
    }
    result = engine.run("cost-match")
    assert calls == []
    assert any(event["event_type"] == "RESEARCH_ACTION_PLAN_REJECTED"
               for event in engine.sessions["cost-match"].events)
    assert result["audit_valid"]



def test_planner_reserves_mandatory_stage_costs_before_optional_selection():
    optional_calls = []
    engine = OpenEndedResearchOrchestrator({
        "EXPLORE": lambda context: {"searched": True},
        "GENERATE_HYPOTHESIS": lambda context: ["H1"],
        "FORM_COMPETING_THEORIES": lambda context: optional_calls.append(True) or ["T1"],
    }, total_budget=5)
    engine.create_session("reserve", ["Question"])
    engine.sessions["reserve"].queue[0]["cost_estimates"] = {
        "EXPLORE": 1.5, "GENERATE_HYPOTHESIS": 1.5,
    }
    engine.sessions["reserve"].queue[0]["research_candidates"] = [{
        "candidate_id": "theories", "question_id": "Question",
        "action": "FORM_COMPETING_THEORIES", "information_gain": 0.9,
        "uncertainty_reduction": 0.9, "feasibility": 0.9,
        "risk": 0.1, "estimated_cost": 2.5,
    }]
    result = engine.run("reserve")
    plan_event = next(event for event in engine.sessions["reserve"].events
                      if event["event_type"] == "RESEARCH_ACTION_PLAN_CREATED")
    assert plan_event["payload"]["plan"]["available_budget"] == 2.0
    assert plan_event["payload"]["plan"]["selected"] == []
    assert optional_calls == []
    assert result["spent"] == pytest.approx(3.0)
    assert result["remaining"] == pytest.approx(2.0)
    assert result["audit_valid"]
