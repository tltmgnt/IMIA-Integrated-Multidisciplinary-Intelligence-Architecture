import pytest

from imia.research_learning import ResearchLearningLedger, canonical_digest


def _ledger(verifier=lambda _: True):
    return ResearchLearningLedger(evidence_verifier=verifier)


def _forecast(ledger, key="f1", action="EXPLORE"):
    return ledger.register_forecast(
        forecast_id=key, session_id="s1", candidate_id=f"c-{key}",
        question_id="q1", action=action,
        predicted_success_probability=0.8, baseline_success_probability=0.5,
        baseline_id="fixed-v1", predicted_cost=2,
        predicted_information_gain=0.7, predicted_uncertainty_reduction=0.6,
        predicted_feasibility=0.8, predicted_risk=0.2, forecasted_at=10,
    )


def _outcome(ledger, forecast_id="f1", outcome_id="o1", status="SUCCESS"):
    evidence = {"fixture": True, "forecast": forecast_id, "status": status}
    return ledger.record_outcome(
        outcome_id=outcome_id, forecast_id=forecast_id, status=status,
        actual_cost=2.5, actual_information_gain=0.6,
        actual_uncertainty_reduction=0.5, evidence_ref=f"artifact://{forecast_id}",
        evidence_source_id="test-fixture", evidence_payload=evidence,
        evidence_digest=canonical_digest(evidence), observed_at=20,
    )


def test_forecast_and_outcome_are_digest_bound_and_reported():
    ledger = _ledger()
    _forecast(ledger)
    _outcome(ledger)
    report = ledger.report("s1")
    assert report["metrics"]["forecast_count"] == 1
    assert report["metrics"]["verified_outcome_count"] == 1
    assert report["metrics"]["brier_score_model"] == pytest.approx(0.04)
    assert report["learning_effective"] is False
    assert report["knowledge_promoted"] is False


def test_digest_mismatch_is_rejected():
    ledger = _ledger()
    _forecast(ledger)
    with pytest.raises(ValueError, match="does not match"):
        ledger.record_outcome(
            outcome_id="o1", forecast_id="f1", status="FAILURE", actual_cost=1,
            evidence_ref="artifact://x", evidence_source_id="source",
            evidence_payload={"status": "FAILURE"}, evidence_digest="0" * 64,
            observed_at=20, actual_information_gain=0.1,
            actual_uncertainty_reduction=0.1,
        )


def test_outcome_cannot_precede_forecast_or_be_rewritten():
    ledger = _ledger()
    _forecast(ledger)
    evidence = {"ok": True}
    with pytest.raises(ValueError, match="cannot precede"):
        ledger.record_outcome(
            outcome_id="o1", forecast_id="f1", status="SUCCESS", actual_cost=1,
            evidence_ref="artifact://x", evidence_source_id="source",
            evidence_payload=evidence, evidence_digest=canonical_digest(evidence),
            observed_at=9, actual_information_gain=0.1,
            actual_uncertainty_reduction=0.1,
        )
    _outcome(ledger)
    with pytest.raises(ValueError, match="terminal outcome"):
        _outcome(ledger, outcome_id="o2", status="FAILURE")


def test_unverified_and_inconclusive_records_are_retained_but_not_scored():
    ledger = _ledger(verifier=None)
    _forecast(ledger)
    evidence = {"ok": True}
    ledger.record_outcome(
        outcome_id="o1", forecast_id="f1", status="INCONCLUSIVE", actual_cost=1,
        evidence_ref="artifact://x", evidence_source_id="source",
        evidence_payload=evidence, evidence_digest=canonical_digest(evidence),
        observed_at=20,
    )
    report = ledger.report("s1")
    assert report["metrics"]["outcome_count"] == 1
    assert report["metrics"]["scored_outcome_count"] == 0
    assert report["metrics"]["inconclusive_count"] == 1
    assert report["metrics"]["verified_outcome_count"] == 0


def test_failed_verifier_fails_closed():
    ledger = _ledger(verifier=lambda _: False)
    _forecast(ledger)
    _outcome(ledger)
    assert ledger.report("s1")["metrics"]["verified_outcome_count"] == 0


def test_duplicate_outcome_submission_is_atomic():
    from concurrent.futures import ThreadPoolExecutor
    ledger = _ledger()
    _forecast(ledger)
    def submit(_):
        try:
            _outcome(ledger)
            return "recorded"
        except ValueError:
            return "rejected"
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(submit, range(6)))
    assert results.count("recorded") == 1
    assert results.count("rejected") == 5


def test_approval_registry_consumes_matching_request_once():
    from imia.approval_registry import ApprovalRegistry, approval_request_digest
    registry = ApprovalRegistry(
        signing_key=b"x" * 32, authorize_approver=lambda _who, _digest: True,
        clock=lambda: 100,
    )
    envelope = {"session": "s1", "action": "EXPLORE", "adjustment": 0.1}
    digest = approval_request_digest(envelope)
    record = registry.issue(
        request_digest=digest, approver_id="reviewer", reason="reviewed",
        issued_at=100, expires_at=200,
    )
    assert registry.consume(record["approval_id"], request_digest=digest)["allowed"]
    assert registry.consume(record["approval_id"], request_digest=digest)["allowed"] is False
    assert registry.audit_is_valid()


def test_mainline_planner_accepts_only_bounded_approved_priority_adjustments():
    from imia.research_planner import ResearchCandidate, plan_research_actions

    candidates = [
        ResearchCandidate(
            candidate_id="c1", question_id="q1", action="EXPLORE",
            information_gain=0.5, uncertainty_reduction=0.5, feasibility=0.8,
            risk=0.1, estimated_cost=1,
        ),
        ResearchCandidate(
            candidate_id="c2", question_id="q1", action="GENERATE_HYPOTHESIS",
            information_gain=0.5, uncertainty_reduction=0.5, feasibility=0.8,
            risk=0.1, estimated_cost=1,
        ),
    ]
    baseline = plan_research_actions(candidates, available_budget=2)
    adjusted = plan_research_actions(
        candidates, available_budget=2,
        approved_priority_overrides={"GENERATE_HYPOTHESIS": 0.2},
    )
    assert baseline["selected"][0]["action"] == "EXPLORE"
    assert adjusted["selected"][0]["action"] == "GENERATE_HYPOTHESIS"
    assert adjusted["selected"][0]["score_components"]["approved_priority_adjustment"] == 0.2
    assert adjusted["approval_granted"] is False
    assert adjusted["knowledge_promoted"] is False

    with pytest.raises(ValueError, match="between -0.25 and 0.25"):
        plan_research_actions(
            candidates, available_budget=2,
            approved_priority_overrides={"EXPLORE": 0.26},
        )
