import pytest

from imia.approval_registry import ApprovalRegistry
from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_learning import ResearchLearningLedger, canonical_digest
from imia.research_learning_adapter import ResearchLearningAdapter


def _adapter(*, authorize=lambda _who, _digest: True, verifier=lambda _request: True):
    orchestrator = OpenEndedResearchOrchestrator(adapters={})
    orchestrator.create_session("s1", ["question"])
    ledger = ResearchLearningLedger(evidence_verifier=verifier)
    registry = ApprovalRegistry(
        signing_key=b"k" * 32, authorize_approver=authorize, clock=lambda: 100,
    )
    return orchestrator, ledger, ResearchLearningAdapter(orchestrator, ledger, registry)


def _forecast(adapter, key="f1", action="EXPLORE"):
    return adapter.register_forecast(
        forecast_id=key, session_id="s1", candidate_id=f"c-{key}",
        question_id="q1", action=action, predicted_success_probability=0.8,
        baseline_success_probability=0.5, baseline_id="baseline-v1",
        predicted_cost=1, predicted_information_gain=0.7,
        predicted_uncertainty_reduction=0.6, predicted_feasibility=0.8,
        predicted_risk=0.2, forecasted_at=10,
    )


def _outcome(adapter, key="f1", index=1):
    evidence = {"fixture": index, "forecast": key}
    return adapter.record_outcome(
        outcome_id=f"o{index}", forecast_id=key, status="SUCCESS", actual_cost=1,
        actual_information_gain=0.6, actual_uncertainty_reduction=0.5,
        evidence_ref=f"artifact://{key}", evidence_source_id="adapter-test",
        evidence_payload=evidence, evidence_digest=canonical_digest(evidence),
        observed_at=20 + index,
    )


def test_adapter_records_evidence_and_hash_chained_audit_events():
    orchestrator, ledger, adapter = _adapter()
    _forecast(adapter)
    _outcome(adapter)
    snapshot = adapter.snapshot("s1")
    assert snapshot["research_learning"]["metrics"]["verified_outcome_count"] == 1
    assert snapshot["learning_audit_valid"] is True
    event_types = [e["event_type"] for e in orchestrator.sessions["s1"].events]
    assert "LEARNING_FORECAST_REGISTERED" in event_types
    assert "LEARNING_OUTCOME_RECORDED" in event_types
    assert snapshot["knowledge_promoted"] is False
    assert ledger.report("s1")["scientific_truth_established"] is False


def test_unknown_session_is_rejected_before_forecast_mutation():
    _, ledger, adapter = _adapter()
    forecast = {
        "forecast_id": "f1", "session_id": "missing", "candidate_id": "c1",
        "question_id": "q1", "action": "EXPLORE",
        "predicted_success_probability": 0.5, "baseline_success_probability": 0.5,
        "baseline_id": "b1", "predicted_cost": 1, "predicted_information_gain": 0.5,
        "predicted_uncertainty_reduction": 0.5, "predicted_feasibility": 0.5,
        "predicted_risk": 0.2, "forecasted_at": 10,
    }
    with pytest.raises(KeyError, match="unknown research session"):
        adapter.register_forecast(**forecast)
    assert not ledger.forecasts


def test_priority_adjustment_requires_authorized_human():
    _, ledger, adapter = _adapter(authorize=lambda _who, _digest: False)
    for i in range(3):
        _forecast(adapter, key=f"f{i}")
        _outcome(adapter, key=f"f{i}", index=i + 1)
    with pytest.raises(PermissionError, match="not authorized"):
        adapter.approve_priority_adjustment(
            session_id="s1", action="EXPLORE", adjustment=0.1,
            approver_id="reviewer", reason="reviewed evidence",
            approved_at=100, expires_at=200,
        )
    assert ledger.priority_overrides_for_session("s1") == {}


def test_priority_adjustment_is_bounded_and_audited():
    orchestrator, ledger, adapter = _adapter()
    for i in range(3):
        _forecast(adapter, key=f"f{i}")
        _outcome(adapter, key=f"f{i}", index=i + 1)
    result = adapter.approve_priority_adjustment(
        session_id="s1", action="EXPLORE", adjustment=0.1,
        approver_id="reviewer", reason="reviewed evidence",
        approved_at=100, expires_at=200,
    )
    assert result["consumption"]["allowed"] is True
    assert result["priority_overrides"] == {"EXPLORE": 0.1}
    assert result["knowledge_promoted"] is False
    assert orchestrator.audit_is_valid("s1")
    with pytest.raises(ValueError, match="allowed range"):
        adapter.approve_priority_adjustment(
            session_id="s1", action="EXPLORE", adjustment=0.3,
            approver_id="reviewer", reason="out of bounds",
            approved_at=100, expires_at=200,
        )
    assert ledger.priority_overrides_for_session("s1") == {"EXPLORE": 0.1}



def test_approved_learning_adjustment_flows_into_mainline_candidate_planning():
    orchestrator, _, adapter = _adapter()
    for i in range(3):
        _forecast(adapter, key=f"planning-{i}", action="FORM_COMPETING_THEORIES")
        _outcome(adapter, key=f"planning-{i}", index=i + 1)
    adapter.approve_priority_adjustment(
        session_id="s1", action="FORM_COMPETING_THEORIES", adjustment=0.2,
        approver_id="reviewer", reason="verified historical outcomes",
        approved_at=100, expires_at=200,
    )
    queue_item = orchestrator.sessions["s1"].queue[0]
    queue_item["max_planned_actions"] = 1
    queue_item["research_candidates"] = [
        {
            "candidate_id": "a-design", "question_id": "question",
            "action": "DESIGN_EXPERIMENT", "information_gain": 0.5,
            "uncertainty_reduction": 0.5, "feasibility": 0.5,
            "risk": 0.1, "estimated_cost": 0.0,
        },
        {
            "candidate_id": "b-theory", "question_id": "question",
            "action": "FORM_COMPETING_THEORIES", "information_gain": 0.5,
            "uncertainty_reduction": 0.5, "feasibility": 0.5,
            "risk": 0.1, "estimated_cost": 0.0,
        },
    ]
    result = orchestrator.run("s1", max_cycles=1)
    plan_event = next(
        event for event in orchestrator.sessions["s1"].events
        if event["event_type"] == "RESEARCH_ACTION_PLAN_CREATED"
    )
    assert plan_event["payload"]["plan"]["selected"][0]["action"] == (
        "FORM_COMPETING_THEORIES"
    )
    assert result["knowledge_promoted"] is False
    assert orchestrator.audit_is_valid("s1")
