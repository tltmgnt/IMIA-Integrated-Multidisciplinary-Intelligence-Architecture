import pytest

from imia.research_assurance_dashboard import build_research_assurance_dashboard


def test_dashboard_preserves_separate_operational_and_epistemic_gates():
    result = build_research_assurance_dashboard(
        orchestrator_snapshot={
            "session_id": "s-1", "state": "PAUSED",
            "processed_questions": ["q1"], "queued_questions": ["q2"],
            "spent": 2.0, "remaining": 8.0, "audit_valid": True,
            "event_count": 4,
            "scheduler": {
                "tasks": [{"task_id": "t1", "status": "QUEUED"}],
                "audit_valid": True,
            },
            "research_learning": {
                "metrics": {"brier_score_model": 0.1},
                "priority_recommendations": [],
            },
        },
        cycle_assurance={
            "status": "BLOCKED", "cycle_id": "cycle-1",
            "campaigns_expected": 6, "campaigns_found": 2,
            "campaigns_valid": 2, "dossiers": [
                {"problem_id": "riemann-hypothesis", "complete": False,
                 "errors": ["formal proof missing"]},
            ],
            "cross_campaign_synthesis_ready": False,
            "solution_claim": False, "theorem_verified": False,
        },
        approval_registry_snapshot={
            "records": [{"status": "ISSUED"}, {"status": "CONSUMED"}],
            "audit_valid": True,
        },
        independent_review_snapshot={
            "records": [{"attestation_id": "review-1"}],
            "audit_valid": True,
        },
        generated_at=123.0,
    )
    assert result["operational"]["status"] == "APPROVAL_REVIEW_REQUIRED"
    assert result["operational"]["queued_questions"] == 1
    assert result["campaign_assurance"]["status"] == "BLOCKED"
    assert result["campaign_assurance"]["dossiers_blocked"] == 1
    assert result["campaign_assurance"]["authenticated_independent_reviews"] == 0
    assert result["campaign_assurance"]["unauthenticated_independent_reviews"] == 1
    assert result["epistemic_assurance"]["scientific_truth_established"] is False
    assert "readiness_score" not in result
    assert result["research_learning"]["metrics"]["brier_score_model"] == 0.1
    assert len(result["dashboard_digest"]) == 64


def test_missing_sources_are_visible_and_never_treated_as_pass():
    result = build_research_assurance_dashboard(generated_at=10)
    assert result["data_completeness"]["sources_provided"] == 0
    assert result["data_completeness"]["sources_expected"] == 7
    assert len(result["data_completeness"]["missing_sources"]) == 7
    assert result["operational"]["status"] == "INSUFFICIENT_SNAPSHOT_DATA"
    assert result["campaign_assurance"]["status"] == "NOT_PROVIDED"
    assert result["epistemic_assurance"]["status"] == "CYCLE_ASSURANCE_INCOMPLETE"


def test_invalid_audit_budget_and_cancellation_trigger_operational_hold():
    result = build_research_assurance_dashboard(
        orchestrator_snapshot={
            "session_id": "s-2", "state": "PAUSED",
            "processed_questions": [], "queued_questions": [],
            "spent": 10.0, "remaining": 0.0, "audit_valid": False,
            "scheduler": {
                "tasks": [{"task_id": "t1", "status": "CANCELLATION_REQUESTED"}],
                "audit_valid": False,
            },
        },
        approval_registry_snapshot={"records": [], "audit_valid": False},
        independent_review_snapshot={"records": [], "audit_valid": False},
        generated_at=10,
    )
    assert result["operational"]["status"] == "STOP_OR_HOLD"
    assert {
        "SESSION_BUDGET_EXHAUSTED", "SESSION_AUDIT_INVALID",
        "SCHEDULER_AUDIT_INVALID", "APPROVAL_AUDIT_INVALID",
        "INDEPENDENT_REVIEW_AUDIT_INVALID", "PENDING_TASK_CANCELLATION",
    }.issubset(set(result["operational"]["stop_signals"]))


def test_hard_stop_signal_takes_precedence_over_missing_governance_snapshot():
    result = build_research_assurance_dashboard(
        orchestrator_snapshot={
            "session_id": "s-missing-governance", "state": "PAUSED",
            "processed_questions": [], "queued_questions": [],
            "remaining": 0.0, "spent": 5.0, "audit_valid": True,
            "scheduler": {"tasks": [], "audit_valid": True},
        },
        generated_at=10,
    )
    assert result["operational"]["status"] == "STOP_OR_HOLD"
    assert "SESSION_BUDGET_EXHAUSTED" in result["operational"]["stop_signals"]
    assert "approvals" in result["data_completeness"]["missing_sources"]


def test_complete_cycle_is_not_reported_as_a_theorem_proof():
    result = build_research_assurance_dashboard(
        cycle_assurance={
            "status": "COMPLETE", "cycle_id": "cycle-2",
            "cycle_complete": True, "campaigns_expected": 6,
            "campaigns_found": 6, "campaigns_valid": 6,
            "dossiers": [{"complete": True} for _ in range(6)],
            "cross_campaign_synthesis_ready": True,
        },
        generated_at=10,
    )
    assert result["campaign_assurance"]["cycle_complete"] is True
    assert result["epistemic_assurance"]["status"] == "M66_REVIEW_NOT_REPORTED_VERIFIED"
    assert result["epistemic_assurance"]["scientific_truth_established"] is False
    assert result["campaign_assurance"]["theorem_verified"] is False


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1])
def test_dashboard_rejects_invalid_timestamp(bad):
    with pytest.raises(ValueError, match="generated_at"):
        build_research_assurance_dashboard(generated_at=bad)


def test_dashboard_rejects_malformed_scheduler_snapshot():
    with pytest.raises(ValueError, match="scheduler.tasks"):
        build_research_assurance_dashboard(
            orchestrator_snapshot={"scheduler": {"tasks": "not-a-list"}},
        )


def test_orchestrator_exposes_integrated_read_only_assurance_dashboard():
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
            "status": "BLOCKED", "cycle_id": "cycle-dashboard",
            "cycle_complete": False, "campaigns_expected": 6,
            "campaigns_found": 0, "campaigns_valid": 0, "dossiers": [],
        },
        approval_registry_snapshot={"records": [], "audit_valid": True},
        independent_review_snapshot={"records": [], "audit_valid": True},
        m66_review_assessment={
            "independent_review_attestations_verified": True,
            "reviewer_identity_authenticated": True,
        },
        m67_reproduction_assessment={
            "independent_execution_verified": True,
            "execution_attestation_verified": True,
        },
        ci_evidence={
            "commit_sha": "test-commit",
            "checks": [{"name": "python-suite", "status": "completed", "conclusion": "success"}],
        },
        expected_commit_sha="test-commit",
        generated_at=500,
    )
    assert dashboard["ci_verification"]["status"] == "PASSED"
    assert dashboard["m66_review_assessment"]["status"] == "REPORTED_VERIFIED"
    assert dashboard["m67_reproduction_assessment"]["status"] == "REPORTED_VERIFIED"
    assert dashboard["operational"]["action_execution_counts"]["EXPLORE"] == 1
    assert dashboard["operational"]["event_type_counts"]["ACTION_EXECUTED"] == 1
    assert dashboard["campaign_assurance"]["status"] == "BLOCKED"
    assert dashboard["epistemic_assurance"]["scientific_truth_established"] is False
    assert dashboard["data_completeness"]["sources_provided"] == 7


def test_dashboard_rejects_invalid_event_and_result_summaries():
    with pytest.raises(TypeError, match="event_summary"):
        build_research_assurance_dashboard(
            orchestrator_snapshot={"event_summary": []},
            generated_at=10,
        )
    with pytest.raises(ValueError, match="result_record_counts"):
        build_research_assurance_dashboard(
            orchestrator_snapshot={"result_record_counts": {"FAILURE": -1}},
            generated_at=10,
        )



def complete_cycle():
    return {
        "status": "COMPLETE", "cycle_id": "cycle-complete",
        "cycle_complete": True, "campaigns_expected": 6,
        "campaigns_found": 6, "campaigns_valid": 6,
        "dossiers": [{"complete": True} for _ in range(6)],
        "cross_campaign_synthesis_ready": True,
    }


def test_ci_is_passed_only_for_exact_expected_head_and_successful_checks():
    ci = {
        "commit_sha": "abc123",
        "checks": [
            {"name": "python-suite", "status": "completed", "conclusion": "success"},
            {"name": "lean", "status": "completed", "conclusion": "success"},
        ],
    }
    result = build_research_assurance_dashboard(
        ci_evidence=ci, expected_commit_sha="abc123", generated_at=10,
    )
    assert result["ci_verification"]["status"] == "PASSED"
    assert result["ci_verification"]["check_count"] == 2

    stale = build_research_assurance_dashboard(
        ci_evidence=ci, expected_commit_sha="different-sha", generated_at=10,
    )
    assert stale["ci_verification"]["status"] == "STALE_COMMIT"

    failed = build_research_assurance_dashboard(
        ci_evidence={
            "commit_sha": "abc123",
            "checks": [{"name": "pytest", "status": "completed", "conclusion": "failure"}],
        },
        expected_commit_sha="abc123", generated_at=10,
    )
    assert failed["ci_verification"]["status"] == "FAILED"

    pending = build_research_assurance_dashboard(
        ci_evidence={
            "commit_sha": "abc123",
            "checks": [{"name": "lean", "status": "in_progress", "conclusion": None}],
        },
        expected_commit_sha="abc123", generated_at=10,
    )
    assert pending["ci_verification"]["status"] == "PENDING"


def test_m66_m67_and_evidence_lineage_are_visible_without_overclaiming():
    result = build_research_assurance_dashboard(
        cycle_assurance=complete_cycle(),
        m66_review_assessment={
            "status": "UNDER_REVIEW",
            "independent_review_attestations_verified": True,
            "reviewer_identity_authenticated": True,
        },
        m67_reproduction_assessment={
            "status": "REPRODUCED_REVIEW_RECORD",
            "independent_execution_verified": True,
            "execution_attestation_verified": True,
        },
        orchestrator_snapshot={
            "research_learning": {
                "metrics": {
                    "outcome_count": 2, "unverified_outcome_count": 1,
                    "verified_outcome_count": 1,
                },
                "outcomes": [
                    {
                        "outcome_id": "o-1", "forecast_id": "f-1",
                        "status": "SUCCESS", "evidence_ref": "artifact://verified",
                        "evidence_source_id": "trusted-source", "evidence_digest": "a" * 64,
                        "evidence_verified": True,
                        "evidence_verification_status": "VERIFIED",
                        "outcome_digest": "b" * 64,
                    },
                    {
                        "outcome_id": "o-2", "forecast_id": "f-2",
                        "status": "FAILURE", "evidence_ref": "artifact://unverified",
                        "evidence_source_id": "unknown-source", "evidence_digest": "c" * 64,
                        "evidence_verified": False,
                        "evidence_verification_status": "NO_VERIFIER",
                        "outcome_digest": "d" * 64,
                    },
                ],
            },
        },
        generated_at=10,
    )
    assert result["m66_review_assessment"]["status"] == "REPORTED_VERIFIED"
    assert result["m67_reproduction_assessment"]["status"] == "REPORTED_VERIFIED"
    assert result["m66_review_assessment"]["dashboard_independently_verified"] is False
    assert (
        result["research_learning"]["evidence_verification_status"]
        == "UNVERIFIED_OUTCOMES_PRESENT"
    )
    assert len(result["research_learning"]["evidence_lineage"]) == 2
    assert result["epistemic_assurance"]["status"] == "UNVERIFIED_RESEARCH_OUTCOMES"
    assert result["epistemic_assurance"]["scientific_truth_established"] is False


def test_cycle_complete_flag_cannot_override_incomplete_dossier_set():
    cycle = complete_cycle()
    cycle["dossiers"] = cycle["dossiers"][:-1]
    result = build_research_assurance_dashboard(
        cycle_assurance=cycle, generated_at=10,
    )
    assert result["campaign_assurance"]["cycle_complete"] is False
    assert result["epistemic_assurance"]["status"] == "CYCLE_ASSURANCE_INCOMPLETE"


def test_ci_without_expected_commit_is_not_reported_as_pass():
    result = build_research_assurance_dashboard(
        ci_evidence={
            "commit_sha": "abc123",
            "checks": [{"name": "pytest", "status": "completed", "conclusion": "success"}],
        },
        generated_at=10,
    )
    assert result["ci_verification"]["status"] == "UNBOUND_TO_EXPECTED_COMMIT"
