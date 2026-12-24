from copy import deepcopy

import pytest

from imia.continuous_monitoring import (
    create_monitoring_event,
    evaluate_continuous_assurance,
    sha256_json,
    validate_monitoring_chain,
)


def _event(sequence, previous=None, **overrides):
    args = {
        "system_id": "research-agent",
        "system_version": "1.0.0",
        "event_type": "HEARTBEAT",
        "severity": "INFO",
        "observed_at": f"2026-12-24T10:0{sequence}:00-08:00",
        "snapshot": {"model": "m1", "policy": "p1", "tools": ["read"]},
        "details": {"source": "test-monitor"},
        "sequence": sequence,
        "previous_event_hash": previous,
    }
    args.update(overrides)
    return create_monitoring_event(**args)


def test_hash_chained_events_validate_and_link():
    first = _event(0)
    second = _event(1, first["event_sha256"])
    result = validate_monitoring_chain([first, second])
    assert result["valid"] is True
    assert result["event_count"] == 2
    assert result["tamper_evident_only"] is True
    assert result["producer_authenticated"] is False


def test_tampered_event_fails_closed():
    event = _event(0)
    event["details"]["source"] = "tampered"
    result = validate_monitoring_chain([event])
    assert result["valid"] is False


def test_wrong_previous_hash_fails_closed():
    first = _event(0)
    second = _event(1, "a" * 64)
    result = validate_monitoring_chain([first, second])
    assert result["valid"] is False


def test_monitor_failure_holds_even_when_snapshot_matches():
    snapshot = {"model": "m1", "policy": "p1", "tools": ["read"]}
    event = _event(0, event_type="MONITOR_FAILURE", severity="HIGH")
    result = evaluate_continuous_assurance(
        expected_system_id="research-agent",
        expected_snapshot_sha256=sha256_json(snapshot),
        current_snapshot=snapshot,
        events=[event],
    )
    assert result["decision"] == "HOLD_AND_ESCALATE"
    assert result["automatic_action_taken"] is False


def test_configuration_change_requires_hold():
    snapshot = {"model": "m1", "policy": "p1", "tools": ["read"]}
    event = _event(0, event_type="TOOL_PERMISSION_CHANGE", severity="INFO")
    result = evaluate_continuous_assurance(
        expected_system_id="research-agent",
        expected_snapshot_sha256=sha256_json(snapshot),
        current_snapshot=snapshot,
        events=[event],
    )
    assert result["decision"] == "HOLD_AND_ESCALATE"


def test_high_severity_signal_requires_human_review():
    snapshot = {"model": "m1", "policy": "p1", "tools": ["read"]}
    event = _event(0, event_type="DRIFT_ALERT", severity="HIGH")
    result = evaluate_continuous_assurance(
        expected_system_id="research-agent",
        expected_snapshot_sha256=sha256_json(snapshot),
        current_snapshot=snapshot,
        events=[event],
    )
    assert result["decision"] == "HUMAN_REVIEW"


def test_baseline_mismatch_holds():
    baseline = {"model": "m1", "policy": "p1", "tools": ["read"]}
    changed = {"model": "m1", "policy": "p2", "tools": ["read"]}
    result = evaluate_continuous_assurance(
        expected_system_id="research-agent",
        expected_snapshot_sha256=sha256_json(baseline),
        current_snapshot=changed,
        events=[],
    )
    assert result["decision"] == "HOLD_AND_ESCALATE"


def test_clean_heartbeat_can_only_recommend_continue():
    snapshot = {"model": "m1", "policy": "p1", "tools": ["read"]}
    event = _event(0)
    result = evaluate_continuous_assurance(
        expected_system_id="research-agent",
        expected_snapshot_sha256=sha256_json(snapshot),
        current_snapshot=snapshot,
        events=[event],
    )
    assert result["decision"] == "CONTINUE"
    assert result["safety_certified"] is False
    assert result["claim_promotion"] is False
    assert result["automatic_action_taken"] is False


def test_invalid_timestamp_and_event_type_rejected():
    with pytest.raises(ValueError):
        _event(0, observed_at="2026-12-24T10:00:00")
    with pytest.raises(ValueError):
        _event(0, event_type="UNKNOWN")


def test_nonfinite_snapshot_rejected():
    with pytest.raises(ValueError):
        _event(0, snapshot={"bad": float("nan")})


def test_system_identity_mismatch_holds():
    event = _event(0)
    result = evaluate_continuous_assurance(
        expected_system_id="different-agent",
        expected_snapshot_sha256=sha256_json({"model": "m1", "policy": "p1", "tools": ["read"]}),
        current_snapshot={"model": "m1", "policy": "p1", "tools": ["read"]},
        events=[event],
    )
    assert result["decision"] == "HOLD_AND_ESCALATE"
