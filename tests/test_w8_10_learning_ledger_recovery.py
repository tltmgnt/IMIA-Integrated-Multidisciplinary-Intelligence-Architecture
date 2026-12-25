import copy

import pytest

from imia.research_learning import ResearchLearningLedger, canonical_digest


def _populated(verifier=lambda _request: True):
    ledger = ResearchLearningLedger(evidence_verifier=verifier)
    forecast = ledger.register_forecast(
        forecast_id="f1", session_id="s1", candidate_id="c1", question_id="q1",
        action="EXPLORE", predicted_success_probability=0.8,
        baseline_success_probability=0.5, baseline_id="baseline-v1",
        predicted_cost=2, predicted_information_gain=0.7,
        predicted_uncertainty_reduction=0.6, predicted_feasibility=0.8,
        predicted_risk=0.2, forecasted_at=10,
    )
    evidence = {"measurement": {"gain": 0.6}, "source": "lab-record-1"}
    ledger.record_outcome(
        outcome_id="o1", forecast_id=forecast["forecast_id"], status="SUCCESS",
        actual_cost=2.5, actual_information_gain=0.6,
        actual_uncertainty_reduction=0.5, evidence_ref="artifact://evidence-1",
        evidence_source_id="lab-record-1", evidence_payload=evidence,
        evidence_digest=canonical_digest(evidence), observed_at=20,
    )
    return ledger, evidence


def test_fresh_ledger_restore_revalidates_retained_evidence_and_preserves_report():
    calls = []
    ledger, evidence = _populated()
    snapshot = ledger.snapshot()
    restored = ResearchLearningLedger.from_snapshot(
        snapshot, evidence_verifier=lambda request: calls.append(request) or True,
    )
    assert len(calls) == 1
    assert calls[0]["evidence_payload"] == evidence
    assert restored.snapshot() == snapshot
    assert restored.report("s1")["metrics"] == ledger.report("s1")["metrics"]
    assert restored.report("s1")["scientific_truth_established"] is False


def test_restore_without_verifier_downgrades_previously_verified_outcome():
    ledger, _ = _populated()
    restored = ResearchLearningLedger.from_snapshot(ledger.snapshot(), evidence_verifier=None)
    assert restored.report("s1")["metrics"]["verified_outcome_count"] == 0
    assert restored.report("s1")["metrics"]["unverified_outcome_count"] == 1


def test_restore_rejects_tampered_retained_evidence():
    ledger, _ = _populated()
    snapshot = copy.deepcopy(ledger.snapshot())
    snapshot["outcomes"][0]["evidence_payload"]["measurement"]["gain"] = 0.99
    with pytest.raises(ValueError, match="evidence digest mismatch"):
        ResearchLearningLedger.from_snapshot(snapshot, evidence_verifier=lambda _: True)


def test_restore_rejects_tampered_forecast_digest():
    ledger, _ = _populated()
    snapshot = copy.deepcopy(ledger.snapshot())
    snapshot["forecasts"][0]["predicted_cost"] = 999
    with pytest.raises(ValueError, match="forecast digest mismatch"):
        ResearchLearningLedger.from_snapshot(snapshot, evidence_verifier=lambda _: True)


def test_restore_rejects_unsupported_schema_and_duplicate_ids():
    ledger, _ = _populated()
    snapshot = copy.deepcopy(ledger.snapshot())
    snapshot["schema"] = "imia.research-learning-ledger.v999"
    with pytest.raises(ValueError, match="unsupported"):
        ResearchLearningLedger.from_snapshot(snapshot, evidence_verifier=lambda _: True)
    snapshot = copy.deepcopy(ledger.snapshot())
    snapshot["forecasts"].append(dict(snapshot["forecasts"][0]))
    with pytest.raises(ValueError, match="duplicate forecast"):
        ResearchLearningLedger.from_snapshot(snapshot, evidence_verifier=lambda _: True)


def test_restore_does_not_activate_priority_override_without_authority():
    ledger, _ = _populated()
    # A valid-looking historical approval cannot be reconstructed from the ledger alone.
    snapshot = copy.deepcopy(ledger.snapshot())
    snapshot["priority_review_history"]["s1"] = [{
        "session_id": "s1", "action": "EXPLORE", "previous_adjustment": 0.0,
        "new_adjustment": 0.1, "approval_record_id": "approval-1",
        "approval_request_digest": "a" * 64, "approver_id": "reviewer",
        "reason_digest": "b" * 64, "report_digest": "c" * 64,
        "approved_at": 100.0, "adjustment_digest": "",
        "priority_changed_automatically": False,
    }]
    record = snapshot["priority_review_history"]["s1"][0]
    record["adjustment_digest"] = canonical_digest({
        key: value for key, value in record.items()
        if key not in {"adjustment_digest", "priority_changed_automatically"}
    })
    snapshot["priority_overrides"]["s1"] = {"EXPLORE": 0.1}
    with pytest.raises(ValueError, match="approval authority required"):
        ResearchLearningLedger.from_snapshot(snapshot, evidence_verifier=lambda _: True)


def test_restore_rejects_stale_or_consumed_priority_approval():
    ledger, _ = _populated()
    snapshot = copy.deepcopy(ledger.snapshot())
    record = {
        "session_id": "s1", "action": "EXPLORE", "previous_adjustment": 0.0,
        "new_adjustment": 0.1, "approval_record_id": "approval-1",
        "approval_request_digest": "a" * 64, "approver_id": "reviewer",
        "reason_digest": "b" * 64, "report_digest": "c" * 64,
        "approved_at": 100.0, "priority_changed_automatically": False,
    }
    record["adjustment_digest"] = canonical_digest({
        key: value for key, value in record.items()
        if key not in {"adjustment_digest", "priority_changed_automatically"}
    })
    snapshot["priority_review_history"]["s1"] = [record]
    snapshot["priority_overrides"]["s1"] = {"EXPLORE": 0.1}
    with pytest.raises(ValueError, match="stale, consumed"):
        ResearchLearningLedger.from_snapshot(
            snapshot, evidence_verifier=lambda _: True,
            approval_validator=lambda _record: False,
        )


def test_restore_rejects_discontinuous_approval_history():
    ledger, _ = _populated()
    snapshot = copy.deepcopy(ledger.snapshot())
    record = {
        "session_id": "s1", "action": "EXPLORE", "previous_adjustment": 0.2,
        "new_adjustment": 0.1, "approval_record_id": "approval-1",
        "approval_request_digest": "a" * 64, "approver_id": "reviewer",
        "reason_digest": "b" * 64, "report_digest": "c" * 64,
        "approved_at": 100.0, "priority_changed_automatically": False,
    }
    record["adjustment_digest"] = canonical_digest({
        key: value for key, value in record.items()
        if key not in {"adjustment_digest", "priority_changed_automatically"}
    })
    snapshot["priority_review_history"]["s1"] = [record]
    snapshot["priority_overrides"]["s1"] = {"EXPLORE": 0.1}
    with pytest.raises(ValueError, match="discontinuous"):
        ResearchLearningLedger.from_snapshot(
            snapshot, evidence_verifier=lambda _: True,
            approval_validator=lambda _record: True,
        )
