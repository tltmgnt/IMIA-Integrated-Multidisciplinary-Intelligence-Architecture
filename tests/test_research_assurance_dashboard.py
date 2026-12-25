"""Tests for the mainline read-only research assurance dashboard."""

import pytest

from imia.research_assurance_dashboard import build_research_assurance_dashboard


def test_dashboard_keeps_operational_and_epistemic_gates_separate():
    result = build_research_assurance_dashboard(
        orchestrator_snapshot={
            "session_id": "s-1",
            "state": "PAUSED",
            "processed_questions": ["q1"],
            "queued_questions": [{"question": "q2"}],
            "results": [{"record_type": "EXPERIMENT_RESULT"}],
            "events": [
                {"event_type": "ACTION_EXECUTED", "payload": {"action": "EXPLORE"}},
                {"event_type": "ACTION_BLOCKED", "payload": {
                    "action": "DESIGN_EXPERIMENT", "decision": "APPROVAL_REQUIRED"
                }},
            ],
            "spent": 2.0,
            "remaining": 8.0,
            "audit_valid": True,
        },
        cycle_assurance={
            "status": "BLOCKED",
            "cycle_id": "cycle-1",
            "campaigns_expected": 6,
            "campaigns_found": 2,
            "campaigns_valid": 2,
            "dossiers": [{
                "problem_id": "bounded-example",
                "complete": False,
                "errors": ["formal proof missing"],
            }],
        },
        approval_registry_snapshot={
            "records": [{"status": "ISSUED"}, {"status": "CONSUMED"}],
            "audit_valid": True,
        },
        independent_review_snapshot={
            "records": [{"attestation_id": "review-1"}],
            "audit_valid": True,
        },
        research_learning_snapshot={
            "metrics": {"brier_score_model": 0.1},
            "priority_recommendations": [],
        },
        generated_at=123.0,
    )
    assert result["operational"]["status"] == "APPROVAL_REVIEW_REQUIRED"
    assert result["operational"]["queued_questions"] == 1
    assert result["operational"]["action_execution_counts"] == {"EXPLORE": 1}
    assert result["operational"]["blocked_action_decision_counts"] == {
        "APPROVAL_REQUIRED": 1
    }
    assert result["campaign_assurance"]["status"] == "BLOCKED"
    assert result["campaign_assurance"]["dossiers_blocked"] == 1
    assert result["campaign_assurance"]["unauthenticated_independent_reviews"] == 1
    assert result["epistemic_assurance"]["scientific_truth_established"] is False
    assert "readiness_score" not in result
    assert result["research_learning"]["metrics"]["brier_score_model"] == 0.1
    assert len(result["dashboard_digest"]) == 64


def test_missing_sources_are_visible_and_never_count_as_pass():
    result = build_research_assurance_dashboard(generated_at=10)
    assert result["data_completeness"]["sources_provided"] == 0
    assert result["data_completeness"]["sources_expected"] == 6
    assert len(result["data_completeness"]["missing_sources"]) == 6
    assert result["operational"]["status"] == "INSUFFICIENT_SNAPSHOT_DATA"
    assert result["campaign_assurance"]["status"] == "NOT_PROVIDED"
    assert result["epistemic_assurance"]["scientific_truth_established"] is False


def test_invalid_audits_budget_and_pending_cancellation_trigger_hold():
    result = build_research_assurance_dashboard(
        orchestrator_snapshot={
            "session_id": "s-2",
            "state": "PAUSED",
            "processed_questions": [],
            "queued_questions": [],
            "results": [],
            "events": [],
            "spent": 10.0,
            "remaining": 0.0,
            "audit_valid": False,
        },
        approval_registry_snapshot={"records": [], "audit_valid": False},
        independent_review_snapshot={"records": [], "audit_valid": False},
        scheduler_snapshot={
            "tasks": [{"task_id": "t1", "status": "CANCELLATION_REQUESTED"}],
            "audit_valid": False,
        },
        generated_at=10,
    )
    assert result["operational"]["status"] == "STOP_OR_HOLD"
    assert {
        "SESSION_BUDGET_EXHAUSTED",
        "SESSION_AUDIT_INVALID",
        "SCHEDULER_AUDIT_INVALID",
        "APPROVAL_AUDIT_INVALID",
        "INDEPENDENT_REVIEW_AUDIT_INVALID",
        "PENDING_TASK_CANCELLATION",
    }.issubset(set(result["operational"]["stop_signals"]))


def test_complete_cycle_record_is_not_reported_as_scientific_proof():
    result = build_research_assurance_dashboard(
        cycle_assurance={
            "status": "COMPLETE",
            "cycle_id": "cycle-2",
            "cycle_complete": True,
            "campaigns_expected": 6,
            "campaigns_found": 6,
            "campaigns_valid": 6,
            "dossiers": [{"complete": True} for _ in range(6)],
            "cross_campaign_synthesis_ready": True,
        },
        generated_at=10,
    )
    assert result["epistemic_assurance"]["status"] == (
        "CYCLE_RECORD_COMPLETE_NOT_SCIENTIFIC_PROOF"
    )
    assert result["epistemic_assurance"]["scientific_truth_established"] is False
    assert result["campaign_assurance"]["theorem_verified"] is False


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1])
def test_dashboard_rejects_invalid_timestamp(bad):
    with pytest.raises(ValueError, match="generated_at"):
        build_research_assurance_dashboard(generated_at=bad)


def test_dashboard_rejects_malformed_collections():
    with pytest.raises(ValueError, match="question collections"):
        build_research_assurance_dashboard(
            orchestrator_snapshot={"queued_questions": "not-a-list"}
        )
    with pytest.raises(ValueError, match="scheduler tasks"):
        build_research_assurance_dashboard(
            scheduler_snapshot={"tasks": "not-a-list"}
        )


def test_orchestrator_exposes_integrated_read_only_dashboard():
    from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator

    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda context: {"observed": True}},
        total_budget=5,
    )
    engine.create_session("session-dashboard", ["bounded test question"])
    engine.run("session-dashboard", max_cycles=1)
    dashboard = engine.assurance_dashboard(
        "session-dashboard",
        cycle_assurance={
            "status": "BLOCKED",
            "cycle_id": "cycle-dashboard",
            "cycle_complete": False,
            "campaigns_expected": 6,
            "campaigns_found": 0,
            "campaigns_valid": 0,
            "dossiers": [],
        },
        approval_registry_snapshot={"records": [], "audit_valid": True},
        independent_review_snapshot={"records": [], "audit_valid": True},
        generated_at=500,
    )
    assert dashboard["operational"]["action_execution_counts"] == {"EXPLORE": 1}
    assert dashboard["operational"]["event_type_counts"]["ACTION_EXECUTED"] == 1
    assert dashboard["campaign_assurance"]["status"] == "BLOCKED"
    assert dashboard["epistemic_assurance"]["scientific_truth_established"] is False


def test_dashboard_rejects_invalid_event_payloads_and_budget():
    with pytest.raises(ValueError, match="event payloads"):
        build_research_assurance_dashboard(
            orchestrator_snapshot={"events": [{"event_type": "X", "payload": []}]}
        )
    with pytest.raises(ValueError, match="remaining budget"):
        build_research_assurance_dashboard(
            orchestrator_snapshot={"remaining": -1}
        )


def test_dashboard_is_deterministic_for_fixed_snapshots_and_timestamp():
    kwargs = {
        "orchestrator_snapshot": {
            "session_id": "s-3",
            "state": "PAUSED",
            "processed_questions": [],
            "queued_questions": [],
            "results": [],
            "events": [],
            "spent": 0,
            "remaining": 1,
            "audit_valid": True,
        },
        "approval_registry_snapshot": {"records": [], "audit_valid": True},
        "generated_at": 42,
    }
    first = build_research_assurance_dashboard(**kwargs)
    second = build_research_assurance_dashboard(**kwargs)
    assert first == second
