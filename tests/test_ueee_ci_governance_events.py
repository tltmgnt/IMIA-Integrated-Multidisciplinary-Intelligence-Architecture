import pytest

from imia.research_event_store import ResearchEventStore
from imia.ueee_ci_governance_events import (
    CIGovernanceEvidenceError,
    record_ci_governance_event,
)

CONTEXT = {"experiment_id": "exp-ci", "source_component": "github-actions",
           "source_commit": "a" * 40}


def observation(**values):
    base = {"observation_id": "obs-1", "workflow": "ci.yml", "run_id": "run-1",
            "observed_commit": "a" * 40}
    base.update(values)
    return base


@pytest.mark.parametrize("event_id,extra,disposition", [
    ("E097", {"conclusion": "success", "check_name": "unit"}, "PASS"),
    ("E098", {"conclusion": "failure", "check_name": "unit",
              "log_artifact_id": "logs-1", "diagnostic": "assertion failed"}, "REPAIR"),
    ("E099", {"status": "queued"}, "PENDING"),
    ("E100", {"status": "cancelled", "cancellation_reason": "operator cancelled"}, "CANCELLED"),
    ("E101", {"status": "timed_out", "timeout_seconds": 60}, "TIMEOUT"),
    ("E102", {"status": "skipped", "skip_reason": "path filter",
              "skip_permitted": False}, "REVIEW"),
    ("E103", {"required_checks": ["unit", "lint"],
              "observed_checks": ["unit"]}, "BLOCKED"),
    ("E106", {"conflicting_commits": ["a", "b"],
              "conflict_description": "overlapping updates"}, "BLOCKED"),
    ("E107", {"rejection_reason": "required review absent",
              "protection_requirement": "one approving review"}, "BLOCKED"),
    ("E108", {"required_gates_passed": False, "merge_prevented": True}, "BLOCKED"),
    ("E109", {"outage_diagnostic": "GitHub Actions unavailable"}, "PENDING"),
    ("E110", {"previous_workflow_config_digest": "b" * 64,
              "current_workflow_config_digest": "c" * 64}, "REVIEW"),
])
def test_e097_e110_event_contracts(event_id, extra, disposition):
    result = record_ci_governance_event(event_id=event_id, context=CONTEXT,
                                        observation=observation(**extra))
    assert result["event"]["disposition"] == disposition
    assert result["event"]["claim_state_transition"] == "NONE"
    assert result["event"]["evidence_promotion"] == "NOT_AUTHORIZED"
    assert result["event"]["merge_authorization"] == "NOT_GRANTED"


def test_e097_requires_exact_head_and_success():
    with pytest.raises(CIGovernanceEvidenceError, match="exact context commit"):
        record_ci_governance_event(event_id="E097", context=CONTEXT,
                                   observation=observation(observed_commit="d" * 40,
                                                           conclusion="success",
                                                           check_name="unit"))
    with pytest.raises(CIGovernanceEvidenceError, match="conclusion"):
        record_ci_governance_event(event_id="E097", context=CONTEXT,
                                   observation=observation(conclusion="failure",
                                                           check_name="unit"))


def test_e103_requires_missing_required_check():
    with pytest.raises(CIGovernanceEvidenceError, match="at least one missing"):
        record_ci_governance_event(event_id="E103", context=CONTEXT,
                                   observation=observation(required_checks=["unit"],
                                                           observed_checks=["unit"]))


def test_e104_stale_commit_is_not_final_head_evidence():
    result = record_ci_governance_event(
        event_id="E104", context=CONTEXT,
        observation=observation(observed_commit="d" * 40))
    assert result["event"]["disposition"] == "STALE"
    assert result["event"]["details"]["expected_commit"] == "a" * 40


def test_e105_requires_new_ci_after_commit_changes():
    result = record_ci_governance_event(
        event_id="E105", context=CONTEXT,
        observation=observation(successful_ci_commit="a" * 40,
                                current_commit="d" * 40))
    assert result["event"]["details"]["new_ci_required"] is True
    with pytest.raises(CIGovernanceEvidenceError, match="commit change"):
        record_ci_governance_event(
            event_id="E105", context=CONTEXT,
            observation=observation(successful_ci_commit="a" * 40,
                                    current_commit="a" * 40))


def test_e097_receipt_is_append_only_and_idempotent(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    kwargs = {"event_id": "E097", "context": CONTEXT,
              "observation": observation(conclusion="success", check_name="unit"),
              "event_store": store, "session_id": "ci-session"}
    first = record_ci_governance_event(**kwargs)
    second = record_ci_governance_event(**kwargs)
    assert first["persisted"] is True
    assert first["idempotent_replay"] is False
    assert second["idempotent_replay"] is True
    assert len(store.read_events("ci-session")) == 1


def test_observation_id_cannot_be_reused_for_conflicting_evidence(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    common = {"event_id": "E098", "context": CONTEXT, "event_store": store,
              "session_id": "ci-session"}
    record_ci_governance_event(**common, observation=observation(
        conclusion="failure", check_name="unit", log_artifact_id="logs-1",
        diagnostic="first failure"))
    with pytest.raises(CIGovernanceEvidenceError, match="conflicting"):
        record_ci_governance_event(**common, observation=observation(
            conclusion="failure", check_name="unit", log_artifact_id="logs-2",
            diagnostic="different failure"))


def test_e110_rejects_unchanged_or_malformed_config_digest():
    with pytest.raises(CIGovernanceEvidenceError, match="changed workflow"):
        record_ci_governance_event(
            event_id="E110", context=CONTEXT,
            observation=observation(previous_workflow_config_digest="b" * 64,
                                    current_workflow_config_digest="b" * 64))


def test_e103_all_required_checks_missing_accepts_empty_observed_set():
    result = record_ci_governance_event(
        event_id="E103", context=CONTEXT,
        observation=observation(required_checks=["unit", "lint"], observed_checks=[]),
    )
    assert result["event"]["details"]["missing_required_checks"] == ["lint", "unit"]
