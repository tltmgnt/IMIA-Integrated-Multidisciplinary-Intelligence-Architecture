import pytest

from imia.approval_registry import ApprovalRegistry
from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.open_research_policy import OpenResearchPolicy
from imia.research_scheduler import ResearchTaskSpec
from imia.research_state_store import ResearchStateStore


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

def test_session_checkpoint_restores_inert_state_and_quarantines_running_task(tmp_path):
    database = tmp_path / "research-state.sqlite"
    store = ResearchStateStore(database)
    engine = OpenEndedResearchOrchestrator({}, total_budget=5, state_store=store)
    engine.create_session("recoverable", ["Question"])
    engine.submit_research_tasks("recoverable", [
        ResearchTaskSpec(
            task_id="in-flight", question_id="Question", priority=0.8,
            estimated_cost=1.0, max_attempts=2,
        ),
    ])
    engine.schedule_research_tasks("recoverable")
    engine.start_research_task("recoverable", "in-flight")
    checkpoint = engine.checkpoint_session("recoverable")
    assert checkpoint["stored"] is True
    store.close()

    reopened_store = ResearchStateStore(database)
    restored_engine = OpenEndedResearchOrchestrator(
        {}, total_budget=5, state_store=reopened_store,
    )
    restored = restored_engine.restore_session("recoverable")

    assert restored["restored"] is True
    assert restored["external_actions_redispatched"] is False
    assert restored["approval_records_reconstructed"] is False
    assert restored_engine.sessions["recoverable"].scheduler.task_snapshot(
        "in-flight"
    )["status"] == "INTERRUPTED"
    assert restored_engine.sessions["recoverable"].scheduler.reserved_cost == 0
    assert reopened_store.verify_session("recoverable")["audit_valid"] is True
    assert restored_engine.audit_is_valid("recoverable") is True
    reopened_store.close()


def test_restore_fails_closed_when_events_exist_after_last_checkpoint(tmp_path):
    database = tmp_path / "stale-checkpoint.sqlite"
    store = ResearchStateStore(database)
    engine = OpenEndedResearchOrchestrator({}, total_budget=5, state_store=store)
    engine.create_session("stale", ["Question"])
    engine.checkpoint_session("stale")
    engine.reopen_question(
        "stale", "Question", reason="new evidence", evidence_ref="artifact://evidence",
    )
    store.close()

    reopened_store = ResearchStateStore(database)
    restored_engine = OpenEndedResearchOrchestrator(
        {}, total_budget=5, state_store=reopened_store,
    )
    with pytest.raises(ValueError, match="do not reconcile"):
        restored_engine.restore_session("stale")
    reopened_store.close()


def test_restore_requires_matching_external_approval_registry_state(tmp_path):
    database = tmp_path / "approval-bound-checkpoint.sqlite"
    signing_key = b"a" * 32
    original_registry = ApprovalRegistry(
        signing_key=signing_key, authorize_approver=lambda *_: True,
    )
    original_registry.issue(
        request_digest="a" * 64, approver_id="reviewer",
        reason="authorized test fixture", issued_at=100, expires_at=200,
    )
    store = ResearchStateStore(database)
    engine = OpenEndedResearchOrchestrator(
        {}, total_budget=5, state_store=store, approval_registry=original_registry,
    )
    engine.create_session("approval-bound", ["Question"])
    engine.checkpoint_session("approval-bound")
    store.close()

    reopened_store = ResearchStateStore(database)
    empty_registry = ApprovalRegistry(
        signing_key=signing_key, authorize_approver=lambda *_: True,
    )
    restored_engine = OpenEndedResearchOrchestrator(
        {}, total_budget=5, state_store=reopened_store,
        approval_registry=empty_registry,
    )
    with pytest.raises(ValueError, match="configuration does not match"):
        restored_engine.restore_session("approval-bound")
    assert empty_registry.snapshot()["records"] == []
    reopened_store.close()


def test_restoring_one_session_preserves_other_sessions_learning_state(tmp_path):
    database = tmp_path / "multi-session-learning.sqlite"
    store = ResearchStateStore(database)
    engine = OpenEndedResearchOrchestrator({}, total_budget=5, state_store=store)
    for session_id in ("session-a", "session-b"):
        engine.create_session(session_id, ["Question"])
        engine.register_research_forecast(
            session_id,
            forecast_id=f"forecast-{session_id}",
            candidate_id=f"candidate-{session_id}",
            question_id="Question",
            action="EXPLORE",
            predicted_success_probability=0.8,
            baseline_success_probability=0.5,
            baseline_id="baseline-v1",
            predicted_cost=1,
            predicted_information_gain=0.7,
            predicted_uncertainty_reduction=0.6,
            predicted_feasibility=0.9,
            predicted_risk=0.1,
            forecasted_at=100,
        )
        engine.checkpoint_session(session_id)
    store.close()

    reopened_store = ResearchStateStore(database)
    restored_engine = OpenEndedResearchOrchestrator(
        {}, total_budget=5, state_store=reopened_store,
    )
    restored_engine.restore_session("session-a")
    assert set(restored_engine.learning_ledger.forecasts) == {"forecast-session-a"}
    restored_engine.restore_session("session-b")
    assert set(restored_engine.learning_ledger.forecasts) == {
        "forecast-session-a", "forecast-session-b",
    }
    reopened_store.close()
