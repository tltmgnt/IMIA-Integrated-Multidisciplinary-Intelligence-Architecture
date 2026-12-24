from concurrent.futures import ThreadPoolExecutor

import pytest

from imia.approval_registry import ApprovalRegistry
from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_learning import ResearchLearningLedger, canonical_digest
from imia.research_planner import ResearchCandidate


def verified_ledger():
    return ResearchLearningLedger(evidence_verifier=lambda _: True)


def register(ledger, forecast_id, *, action="EXPLORE", predicted=0.8, baseline=0.5):
    return ledger.register_forecast(
        forecast_id=forecast_id, session_id="session-1",
        candidate_id=f"candidate-{forecast_id}", question_id="q-1",
        action=action, predicted_success_probability=predicted,
        baseline_success_probability=baseline, baseline_id="fixed-baseline-v1",
        predicted_cost=2, predicted_information_gain=0.7,
        predicted_uncertainty_reduction=0.6, predicted_feasibility=0.8,
        predicted_risk=0.2, forecasted_at=100,
    )


def outcome(ledger, forecast_id, outcome_id, status, *, info=0.6, uncertainty=0.5):
    evidence = {"run": forecast_id, "status": status, "fixture": True}
    return ledger.record_outcome(
        outcome_id=outcome_id, forecast_id=forecast_id, status=status,
        actual_cost=2.5, actual_information_gain=info,
        actual_uncertainty_reduction=uncertainty,
        evidence_ref=f"artifact://{forecast_id}",
        evidence_source_id="synthetic-test-source",
        evidence_payload=evidence, evidence_digest=canonical_digest(evidence),
        observed_at=200,
    )


def test_ledger_compares_model_forecasts_with_explicit_baseline():
    ledger = verified_ledger()
    register(ledger, "f-success", predicted=0.9, baseline=0.5)
    register(ledger, "f-failure", predicted=0.2, baseline=0.5)
    outcome(ledger, "f-success", "o-success", "SUCCESS")
    outcome(ledger, "f-failure", "o-failure", "FAILURE")

    report = ledger.report("session-1")
    metrics = report["metrics"]
    assert metrics["forecast_count"] == 2
    assert metrics["outcome_count"] == 2
    assert metrics["scored_outcome_count"] == 2
    assert metrics["brier_score_model"] == pytest.approx(0.025)
    assert metrics["brier_score_baseline"] == pytest.approx(0.25)
    assert metrics["brier_skill_vs_baseline"] == pytest.approx(0.9)
    assert metrics["mean_absolute_cost_error"] == pytest.approx(0.5)
    assert report["learning_effective"] is False
    assert report["priority_overrides"] == {}
    assert report["priority_changed_automatically"] is False
    assert report["knowledge_promoted"] is False


def test_failure_abandonment_and_inconclusive_investigations_are_retained():
    ledger = verified_ledger()
    for forecast_id in ("failed", "abandoned", "inconclusive"):
        register(ledger, forecast_id)
    outcome(ledger, "failed", "o-failed", "FAILURE")
    evidence = {"run": "abandoned", "status": "ABANDONED"}
    ledger.record_outcome(
        outcome_id="o-abandoned", forecast_id="abandoned", status="ABANDONED",
        actual_cost=1, evidence_ref="artifact://abandoned",
        evidence_source_id="source", evidence_payload=evidence,
        evidence_digest=canonical_digest(evidence), observed_at=200,
    )
    evidence = {"run": "inconclusive", "status": "INCONCLUSIVE"}
    ledger.record_outcome(
        outcome_id="o-inconclusive", forecast_id="inconclusive", status="INCONCLUSIVE",
        actual_cost=1, evidence_ref="artifact://inconclusive",
        evidence_source_id="source", evidence_payload=evidence,
        evidence_digest=canonical_digest(evidence), observed_at=201,
    )
    report = ledger.report("session-1")
    assert report["metrics"]["failure_count"] == 1
    assert report["metrics"]["abandoned_count"] == 1
    assert report["metrics"]["inconclusive_count"] == 1
    assert report["metrics"]["outcome_count"] == 3
    assert report["metrics"]["scored_outcome_count"] == 1
    assert {item["status"] for item in report["outcomes"]} == {
        "FAILURE", "ABANDONED", "INCONCLUSIVE",
    }


def test_priority_recommendation_waits_for_minimum_scored_outcomes():
    ledger = verified_ledger()
    for index, status in enumerate(("SUCCESS", "SUCCESS", "FAILURE")):
        forecast_id = f"f-{index}"
        register(ledger, forecast_id, action="DESIGN_EXPERIMENT")
        outcome(ledger, forecast_id, f"o-{index}", status)
    recommendation = ledger.report("session-1")["priority_recommendations"][0]
    assert recommendation["scored_outcomes"] == 3
    assert recommendation["recommendation"] == "ELIGIBLE_FOR_HUMAN_PRIORITY_REVIEW"
    assert recommendation["posterior_mean_success_rate"] == pytest.approx(0.6)
    assert recommendation["priority_changed_automatically"] is False
    assert ledger.report("session-1")["priority_overrides"] == {}


def test_small_sample_and_unresolved_outcomes_never_change_priority():
    ledger = verified_ledger()
    register(ledger, "f-1", action="CROSS_DOMAIN_SEARCH")
    outcome(ledger, "f-1", "o-1", "SUCCESS")
    recommendation = ledger.report("session-1")["priority_recommendations"][0]
    assert recommendation["recommendation"] == "INSUFFICIENT_OUTCOMES_NO_PRIORITY_CHANGE"


def test_evidence_digest_mismatch_rejects_outcome():
    ledger = verified_ledger()
    register(ledger, "f-1")
    with pytest.raises(ValueError, match="does not match"):
        ledger.record_outcome(
            outcome_id="o-1", forecast_id="f-1", status="FAILURE",
            actual_cost=1, actual_information_gain=0.1,
            actual_uncertainty_reduction=0.1, evidence_ref="artifact://x",
            evidence_source_id="source", evidence_payload={"status": "failure"},
            evidence_digest="0" * 64, observed_at=200,
        )


def test_outcome_is_unique_and_cannot_be_rewritten():
    ledger = verified_ledger()
    register(ledger, "f-1")
    outcome(ledger, "f-1", "o-1", "FAILURE")
    with pytest.raises(ValueError, match="terminal outcome"):
        outcome(ledger, "f-1", "o-2", "SUCCESS")


def test_orchestrator_retains_forecasts_outcomes_and_learning_audit_events():
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: {"ok": True}}, total_budget=10,
        evidence_verifier=lambda _: True,
    )
    engine.create_session("session-1", ["Question"])
    forecast, = [engine.register_research_forecast(
        "session-1", forecast_id="f-1", candidate_id="c-1",
        question_id="q-1", action="EXPLORE",
        predicted_success_probability=0.7, baseline_success_probability=0.5,
        baseline_id="baseline-v1", predicted_cost=2,
        predicted_information_gain=0.6, predicted_uncertainty_reduction=0.5,
        predicted_feasibility=0.8, predicted_risk=0.2, forecasted_at=100,
    )["forecast"]]
    evidence = {"output": "bounded observation"}
    result = engine.record_research_outcome(
        "session-1", outcome_id="o-1", forecast_id=forecast["forecast_id"],
        status="FAILURE", actual_cost=1, actual_information_gain=0.1,
        actual_uncertainty_reduction=0.2, evidence_ref="artifact://failure",
        evidence_source_id="test-source", evidence_payload=evidence,
        evidence_digest=canonical_digest(evidence), observed_at=200,
    )
    assert result["learning"]["metrics"]["failure_count"] == 1
    snapshot = engine.snapshot("session-1")
    assert snapshot["research_learning"]["metrics"]["outcome_count"] == 1
    assert engine.audit_is_valid("session-1")
    assert engine.sessions["session-1"].events[-1]["payload"]["evidence_verified"] is True
    assert (
        engine.sessions["session-1"].events[-1]["payload"]["evidence_verification_status"]
        == "VERIFIED"
    )
    assert [event["event_type"] for event in engine.sessions["session-1"].events][-2:] == [
        "RESEARCH_FORECAST_REGISTERED", "RESEARCH_OUTCOME_RETAINED",
    ]


def test_orchestrator_rejects_outcome_for_another_sessions_forecast():
    engine = OpenEndedResearchOrchestrator({"EXPLORE": lambda _: {}}, total_budget=10)
    engine.create_session("session-1", ["Q1"])
    engine.create_session("session-2", ["Q2"])
    engine.register_research_forecast(
        "session-1", forecast_id="f-1", candidate_id="c-1",
        question_id="q-1", action="EXPLORE",
        predicted_success_probability=0.5, baseline_success_probability=0.5,
        baseline_id="baseline-v1", predicted_cost=1,
        predicted_information_gain=0.5, predicted_uncertainty_reduction=0.5,
        predicted_feasibility=0.5, predicted_risk=0.5, forecasted_at=100,
    )
    with pytest.raises(KeyError, match="does not belong"):
        engine.record_research_outcome(
            "session-2", outcome_id="o-1", forecast_id="f-1", status="FAILURE",
            actual_cost=1, evidence_ref="artifact://x", evidence_source_id="source",
            evidence_payload={"failure": True},
            evidence_digest=canonical_digest({"failure": True}), observed_at=200,
            actual_information_gain=0.1, actual_uncertainty_reduction=0.1,
        )



def approval_registry():
    return ApprovalRegistry(
        signing_key=b"w8-6-test-approval-key-at-least-32-bytes!!",
        authorize_approver=lambda actor, digest: actor == "human:research-chair"
        and len(digest) == 64,
        clock=lambda: 300.0,
    )


def prepare_priority_review(engine, session_id="session-1", action="EXPLORE", count=3):
    for index, status in enumerate(("SUCCESS", "FAILURE", "SUCCESS")[:count]):
        forecast_id = f"priority-{index}"
        engine.register_research_forecast(
            session_id, forecast_id=forecast_id, candidate_id=f"candidate-{index}",
            question_id=f"question-{index}", action=action,
            predicted_success_probability=0.7, baseline_success_probability=0.5,
            baseline_id="baseline-v1", predicted_cost=1,
            predicted_information_gain=0.6, predicted_uncertainty_reduction=0.5,
            predicted_feasibility=0.8, predicted_risk=0.2, forecasted_at=100,
        )
        evidence = {"forecast": forecast_id, "status": status}
        engine.record_research_outcome(
            session_id, outcome_id=f"outcome-{index}", forecast_id=forecast_id,
            status=status, actual_cost=1,
            actual_information_gain=0.5, actual_uncertainty_reduction=0.4,
            evidence_ref=f"artifact://{forecast_id}", evidence_source_id="test-source",
            evidence_payload=evidence, evidence_digest=canonical_digest(evidence),
            observed_at=200,
        )


def test_human_approved_priority_review_updates_future_planner_order():
    registry = approval_registry()
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: {"ok": True},
         "DESIGN_EXPERIMENT": lambda _: {"ok": True}},
        total_budget=10, approval_registry=registry,
        evidence_verifier=lambda _: True,
    )
    engine.create_session("session-1", ["Question"])
    prepare_priority_review(engine)
    envelope = engine.build_priority_review_envelope(
        "session-1", "EXPLORE", 0.25,
        reason="Prospective forecast skill exceeded the fixed baseline.",
    )
    record = registry.issue(
        request_digest=envelope["request_digest"],
        approver_id="human:research-chair",
        reason="Approve bounded action-priority adjustment",
        expires_at=400,
    )
    applied = engine.apply_priority_review(
        "session-1", "EXPLORE", 0.25,
        reason="Prospective forecast skill exceeded the fixed baseline.",
        approval_record_id=record["approval_id"],
    )
    assert applied["priority_review"]["previous_adjustment"] == 0.0
    assert applied["priority_review"]["new_adjustment"] == 0.25
    assert applied["priority_review"]["approver_id"] == "human:research-chair"
    assert applied["priority_review"]["approval_request_digest"] == envelope["request_digest"]
    assert applied["priority_review"]["reason_digest"] == envelope["envelope"]["reason_digest"]
    assert applied["learning"]["priority_overrides"]["EXPLORE"] == 0.25
    assert applied["learning"]["priority_changed_by_human_approval"] is True
    assert applied["learning"]["priority_changed_automatically"] is False
    assert registry.record_snapshot(record["approval_id"])["status"] == "CONSUMED"

    candidates = [
        ResearchCandidate(
            candidate_id="lower-base", question_id="q-next", action="EXPLORE",
            information_gain=0.6, uncertainty_reduction=0.6, feasibility=0.6,
            risk=0.1, estimated_cost=1,
        ),
        ResearchCandidate(
            candidate_id="higher-base", question_id="q-next", action="DESIGN_EXPERIMENT",
            information_gain=0.7, uncertainty_reduction=0.7, feasibility=0.7,
            risk=0.1, estimated_cost=1,
        ),
    ]
    result = engine.run_planned_actions(
        "session-1", "q-next", "Next question", candidates, max_actions=2,
    )
    assert result["plan"]["selected"][0]["action"] == "EXPLORE"
    assert result["plan"]["selected"][0]["score_components"]["approved_priority_adjustment"] == 0.25


def test_priority_change_requires_authenticated_approval_registry():
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: {}}, total_budget=10,
        evidence_verifier=lambda _: True,
    )
    engine.create_session("session-1", ["Question"])
    prepare_priority_review(engine)
    with pytest.raises(PermissionError, match="authenticated ApprovalRegistry"):
        engine.apply_priority_review(
            "session-1", "EXPLORE", 0.2, reason="Review", approval_record_id="none",
        )


def test_priority_review_requires_minimum_scored_outcomes():
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: {}}, total_budget=10, approval_registry=approval_registry(),
        evidence_verifier=lambda _: True,
    )
    engine.create_session("session-1", ["Question"])
    prepare_priority_review(engine, count=2)
    with pytest.raises(ValueError, match="minimum scored-outcome threshold"):
        engine.build_priority_review_envelope(
            "session-1", "EXPLORE", 0.2, reason="Review",
        )


def test_priority_approval_is_bound_to_report_digest_and_reason():
    registry = approval_registry()
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: {}}, total_budget=10, approval_registry=registry,
        evidence_verifier=lambda _: True,
    )
    engine.create_session("session-1", ["Question"])
    prepare_priority_review(engine)
    envelope = engine.build_priority_review_envelope(
        "session-1", "EXPLORE", 0.2, reason="Original reason",
    )
    record = registry.issue(
        request_digest=envelope["request_digest"],
        approver_id="human:research-chair",
        reason="Approve",
        expires_at=400,
    )
    with pytest.raises(PermissionError, match="APPROVAL_REQUEST_MISMATCH"):
        engine.apply_priority_review(
            "session-1", "EXPLORE", 0.2,
            reason="Changed reason", approval_record_id=record["approval_id"],
        )
    assert registry.record_snapshot(record["approval_id"])["status"] == "ISSUED"
    assert engine.learning_ledger.priority_overrides_for_session("session-1") == {}


def test_learning_report_change_invalidates_previously_issued_priority_approval():
    registry = approval_registry()
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: {}}, total_budget=10, approval_registry=registry,
        evidence_verifier=lambda _: True,
    )
    engine.create_session("session-1", ["Question"])
    prepare_priority_review(engine)
    envelope = engine.build_priority_review_envelope(
        "session-1", "EXPLORE", 0.2, reason="Review",
    )
    record = registry.issue(
        request_digest=envelope["request_digest"],
        approver_id="human:research-chair",
        reason="Approve",
        expires_at=400,
    )
    prepare_priority_review(engine, count=0)
    extra = {"forecast": "new", "status": "INCONCLUSIVE"}
    engine.register_research_forecast(
        "session-1", forecast_id="new", candidate_id="new-candidate",
        question_id="new-question", action="EXPLORE",
        predicted_success_probability=0.5, baseline_success_probability=0.5,
        baseline_id="baseline-v1", predicted_cost=1,
        predicted_information_gain=0.5, predicted_uncertainty_reduction=0.5,
        predicted_feasibility=0.5, predicted_risk=0.5, forecasted_at=100,
    )
    engine.record_research_outcome(
        "session-1", outcome_id="new-outcome", forecast_id="new",
        status="INCONCLUSIVE", actual_cost=1, evidence_ref="artifact://new",
        evidence_source_id="source", evidence_payload=extra,
        evidence_digest=canonical_digest(extra), observed_at=200,
    )
    with pytest.raises(PermissionError, match="APPROVAL_REQUEST_MISMATCH"):
        engine.apply_priority_review(
            "session-1", "EXPLORE", 0.2,
            reason="Review", approval_record_id=record["approval_id"],
        )
    assert registry.record_snapshot(record["approval_id"])["status"] == "ISSUED"
    assert engine.learning_ledger.priority_overrides_for_session("session-1") == {}


def test_outcome_observation_cannot_precede_preregistered_forecast():
    ledger = verified_ledger()
    register(ledger, "f-1")
    evidence = {"outcome": "SUCCESS"}
    with pytest.raises(ValueError, match="cannot precede"):
        ledger.record_outcome(
            outcome_id="o-1", forecast_id="f-1", status="SUCCESS",
            actual_cost=1, actual_information_gain=0.1,
            actual_uncertainty_reduction=0.1, evidence_ref="artifact://x",
            evidence_source_id="source", evidence_payload=evidence,
            evidence_digest=canonical_digest(evidence), observed_at=99,
        )



def test_consumed_priority_approval_cannot_be_replayed():
    registry = approval_registry()
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: {}}, total_budget=10, approval_registry=registry,
        evidence_verifier=lambda _: True,
    )
    engine.create_session("session-1", ["Question"])
    prepare_priority_review(engine)
    envelope = engine.build_priority_review_envelope(
        "session-1", "EXPLORE", 0.15, reason="One-time priority review",
    )
    record = registry.issue(
        request_digest=envelope["request_digest"],
        approver_id="human:research-chair",
        reason="Approve one bounded priority update",
        expires_at=400,
    )
    engine.apply_priority_review(
        "session-1", "EXPLORE", 0.15,
        reason="One-time priority review",
        approval_record_id=record["approval_id"],
    )
    with pytest.raises(
        PermissionError, match="APPROVAL_REQUEST_MISMATCH|APPROVAL_ALREADY_CONSUMED"
    ):
        engine.apply_priority_review(
            "session-1", "EXPLORE", 0.15,
            reason="One-time priority review",
            approval_record_id=record["approval_id"],
        )
    assert engine.learning_ledger.priority_overrides_for_session("session-1") == {
        "EXPLORE": 0.15,
    }



def test_ledger_public_forecast_and_outcome_views_are_read_only():
    ledger = verified_ledger()
    register(ledger, "f-1")
    with pytest.raises(TypeError):
        ledger.forecasts["forged"] = ledger.forecasts["f-1"]
    outcome(ledger, "f-1", "o-1", "FAILURE")
    with pytest.raises(TypeError):
        ledger.outcomes["forged"] = ledger.outcomes["f-1"]


def test_concurrent_duplicate_outcome_submission_is_atomic():
    ledger = verified_ledger()
    register(ledger, "f-1")

    def submit(_):
        try:
            outcome(ledger, "f-1", "o-1", "FAILURE")
            return "RECORDED"
        except ValueError:
            return "REJECTED"

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(submit, range(8)))
    assert results.count("RECORDED") == 1
    assert results.count("REJECTED") == 7
    assert ledger.report("session-1")["metrics"]["outcome_count"] == 1



def test_unverified_outcomes_are_retained_but_excluded_from_learning_and_priority():
    ledger = ResearchLearningLedger()
    register(ledger, "f-unverified", predicted=0.99, baseline=0.5)
    outcome(ledger, "f-unverified", "o-unverified", "SUCCESS")
    report = ledger.report("session-1")
    assert report["metrics"]["outcome_count"] == 1
    assert report["metrics"]["verified_outcome_count"] == 0
    assert report["metrics"]["unverified_outcome_count"] == 1
    assert report["metrics"]["scored_outcome_count"] == 0
    assert report["metrics"]["brier_score_model"] is None
    assert report["priority_recommendations"] == []
    assert report["outcomes"][0]["evidence_verification_status"] == "NO_VERIFIER"


def test_rejected_or_failing_evidence_verifier_fails_closed():
    rejected = ResearchLearningLedger(evidence_verifier=lambda _: False)
    register(rejected, "f-rejected")
    outcome(rejected, "f-rejected", "o-rejected", "SUCCESS")
    assert rejected.report("session-1")["metrics"]["verified_outcome_count"] == 0
    assert rejected.report("session-1")["outcomes"][0]["evidence_verification_status"] == "REJECTED"

    def broken_verifier(_):
        raise RuntimeError("synthetic verifier unavailable")

    broken = ResearchLearningLedger(evidence_verifier=broken_verifier)
    register(broken, "f-broken")
    outcome(broken, "f-broken", "o-broken", "SUCCESS")
    assert broken.report("session-1")["metrics"]["verified_outcome_count"] == 0
    assert (
        broken.report("session-1")["outcomes"][0]["evidence_verification_status"]
        == "VERIFIER_ERROR"
    )



def test_priority_review_request_identity_binds_proposal_and_reason():
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: {}}, total_budget=10,
        evidence_verifier=lambda _: True,
    )
    engine.create_session("session-1", ["Question"])
    prepare_priority_review(engine)
    first = engine.build_priority_review_envelope(
        "session-1", "EXPLORE", 0.1, reason="Reason A",
    )
    second = engine.build_priority_review_envelope(
        "session-1", "EXPLORE", 0.2, reason="Reason B",
    )
    assert first["request_id"] != second["request_id"]
    assert first["request_digest"] != second["request_digest"]


def test_evidence_verifier_receives_digest_bound_forecast_and_outcome():
    captured = []
    ledger = ResearchLearningLedger(
        evidence_verifier=lambda request: captured.append(request) or True,
    )
    register(ledger, "f-1")
    outcome(ledger, "f-1", "o-1", "SUCCESS")
    assert len(captured) == 1
    assert captured[0]["schema"] == "imia.research-outcome-evidence-verification.v1"
    assert captured[0]["forecast"]["forecast_id"] == "f-1"
    assert captured[0]["outcome"]["outcome_id"] == "o-1"
    assert captured[0]["outcome"]["evidence_digest"] == canonical_digest(
        captured[0]["evidence_payload"]
    )



def test_orchestrator_without_evidence_verifier_retains_but_does_not_learn_from_outcome():
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: {"observed": True}}, total_budget=10,
    )
    engine.create_session("session-1", ["Question"])
    engine.register_research_forecast(
        "session-1", forecast_id="f-1", candidate_id="c-1",
        question_id="q-1", action="EXPLORE",
        predicted_success_probability=0.9, baseline_success_probability=0.5,
        baseline_id="baseline-v1", predicted_cost=1,
        predicted_information_gain=0.5, predicted_uncertainty_reduction=0.4,
        predicted_feasibility=0.8, predicted_risk=0.2, forecasted_at=100,
    )
    evidence = {"observed": True}
    outcome = engine.record_research_outcome(
        "session-1", outcome_id="o-1", forecast_id="f-1",
        status="SUCCESS", actual_cost=1,
        actual_information_gain=0.5, actual_uncertainty_reduction=0.4,
        evidence_ref="artifact://unverified", evidence_source_id="caller",
        evidence_payload=evidence, evidence_digest=canonical_digest(evidence),
        observed_at=200,
    )
    assert outcome["outcome"]["evidence_verified"] is False
    assert outcome["learning"]["metrics"]["verified_outcome_count"] == 0
    assert outcome["learning"]["metrics"]["unverified_outcome_count"] == 1
    assert (
        engine.sessions["session-1"].events[-1]["payload"]["evidence_verification_status"]
        == "NO_VERIFIER"
    )


def test_learning_ledger_restores_verified_records_without_reverification():
    ledger = verified_ledger()
    register(ledger, "restore-forecast")
    outcome(ledger, "restore-forecast", "restore-outcome", "SUCCESS")
    snapshot = ledger.snapshot()
    verifier_calls = []
    restored = ResearchLearningLedger.from_snapshot(
        snapshot, evidence_verifier=lambda request: verifier_calls.append(request) or True,
    )

    assert restored.forecasts["restore-forecast"].forecast_digest == (
        ledger.forecasts["restore-forecast"].forecast_digest
    )
    assert restored.outcomes["restore-forecast"].outcome_digest == (
        ledger.outcomes["restore-forecast"].outcome_digest
    )
    assert verifier_calls == []


def test_learning_ledger_restore_rejects_tampered_forecast():
    ledger = verified_ledger()
    register(ledger, "tampered-forecast")
    snapshot = ledger.snapshot()
    snapshot["forecasts"][0]["predicted_cost"] = 999
    with pytest.raises(ValueError, match="forecast digest"):
        ResearchLearningLedger.from_snapshot(snapshot)
