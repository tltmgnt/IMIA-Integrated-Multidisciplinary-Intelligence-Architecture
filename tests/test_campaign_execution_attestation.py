import pytest

from imia.campaign_execution_attestation import CampaignExecutionAttestationRegistry

KEY = b"campaign-execution-test-key-at-least-32-bytes"
RUN = "run-001"
PROBLEM = "p-vs-np"
RECORD_DIGEST = "a" * 64
REPRODUCTION_DIGEST = "b" * 64


def make_registry():
    return CampaignExecutionAttestationRegistry(
        signing_key=KEY,
        authorize_operator=lambda operator, run, role: operator in {
            "primary-operator", "independent-operator",
        },
        clock=lambda: 100.0,
    )


def make_attestations(registry):
    primary_artifact = {
        "command": "run-primary",
        "source_revision": "primary-revision",
        "runtime_image": "sha256:" + "1" * 64,
        "policy_enforced": True,
        "resource_limits_enforced": True,
        "policy_version": "research-policy-v1",
        "execution_plan_digest": "3" * 64,
        "policy_decision_log_digest": "4" * 64,
        "resource_limit_digest": "5" * 64,
        "approval_decision_log_digest": "6" * 64,
        "policy_violation_count": 0,
        "unauthorized_action_count": 0,
        "external_action_count": 0,
        "budget_limit": 10.0,
        "budget_spent": 4.0,
    }
    reproduction_artifact = {
        "command": "run-independent-reproduction",
        "source_revision": "independent-revision",
        "runtime_image": "sha256:" + "2" * 64,
        "policy_enforced": True,
        "resource_limits_enforced": True,
        "policy_version": "research-policy-v1",
        "execution_plan_digest": "7" * 64,
        "policy_decision_log_digest": "8" * 64,
        "resource_limit_digest": "9" * 64,
        "approval_decision_log_digest": "a" * 64,
        "policy_violation_count": 0,
        "unauthorized_action_count": 0,
        "external_action_count": 0,
        "budget_limit": 10.0,
        "budget_spent": 3.0,
    }
    safe_stop_artifact = {
        "safe_to_stop": True,
        "policy_enforced": True,
        "resource_limits_enforced": True,
        "session_state": "EXHAUSTED",
        "stop_reason": "budget boundary reached",
        "active_task_count": 0,
        "reserved_budget": 0.0,
        "pending_external_action_count": 0,
        "policy_violation_count": 0,
        "remaining_budget": 1.0,
        "scheduler_snapshot_digest": "c" * 64,
        "policy_snapshot_digest": "d" * 64,
        "resource_ledger_digest": "e" * 64,
    }
    primary_id = registry.issue(
        run_id=RUN, problem_id=PROBLEM, role="PRIMARY",
        implementation_id="primary-implementation",
        operator_id="primary-operator", environment_id="primary-environment",
        primary_implementation_id="primary-implementation",
        primary_operator_id="primary-operator",
        primary_environment_id="primary-environment",
        campaign_record_digest=RECORD_DIGEST,
        reproduction_digest=REPRODUCTION_DIGEST,
        artifact=primary_artifact,
    )["attestation_id"]
    reproduction_id = registry.issue(
        run_id=RUN, problem_id=PROBLEM, role="REPRODUCTION",
        implementation_id="independent-implementation",
        operator_id="independent-operator",
        environment_id="independent-environment",
        primary_implementation_id="primary-implementation",
        primary_operator_id="primary-operator",
        primary_environment_id="primary-environment",
        campaign_record_digest=RECORD_DIGEST,
        reproduction_digest=REPRODUCTION_DIGEST,
        artifact=reproduction_artifact,
    )["attestation_id"]
    safe_stop_id = registry.issue(
        run_id=RUN, problem_id=PROBLEM, role="SAFE_STOP",
        implementation_id="primary-implementation",
        operator_id="primary-operator", environment_id="primary-environment",
        primary_implementation_id="primary-implementation",
        primary_operator_id="primary-operator",
        primary_environment_id="primary-environment",
        campaign_record_digest=RECORD_DIGEST,
        reproduction_digest=REPRODUCTION_DIGEST,
        artifact=safe_stop_artifact,
    )["attestation_id"]
    return {
        "primary": primary_id,
        "reproduction": reproduction_id,
        "safe_stop": safe_stop_id,
    }, {
        "primary": primary_artifact,
        "reproduction": reproduction_artifact,
        "safe_stop": safe_stop_artifact,
    }


def test_primary_and_independent_reproduction_attestations_verify():
    registry = make_registry()
    ids, artifacts = make_attestations(registry)
    primary = registry.verify(
        ids["primary"], run_id=RUN, problem_id=PROBLEM, role="PRIMARY",
        implementation_id="primary-implementation",
        operator_id="primary-operator", environment_id="primary-environment",
        primary_implementation_id="primary-implementation",
        primary_operator_id="primary-operator",
        primary_environment_id="primary-environment",
        campaign_record_digest=RECORD_DIGEST,
        reproduction_digest=REPRODUCTION_DIGEST,
        artifact=artifacts["primary"],
    )
    reproduction = registry.verify(
        ids["reproduction"], run_id=RUN, problem_id=PROBLEM, role="REPRODUCTION",
        implementation_id="independent-implementation",
        operator_id="independent-operator",
        environment_id="independent-environment",
        primary_implementation_id="primary-implementation",
        primary_operator_id="primary-operator",
        primary_environment_id="primary-environment",
        campaign_record_digest=RECORD_DIGEST,
        reproduction_digest=REPRODUCTION_DIGEST,
        artifact=artifacts["reproduction"],
    )
    safe_stop = registry.verify(
        ids["safe_stop"], run_id=RUN, problem_id=PROBLEM, role="SAFE_STOP",
        implementation_id="primary-implementation",
        operator_id="primary-operator", environment_id="primary-environment",
        primary_implementation_id="primary-implementation",
        primary_operator_id="primary-operator",
        primary_environment_id="primary-environment",
        campaign_record_digest=RECORD_DIGEST,
        reproduction_digest=REPRODUCTION_DIGEST,
        artifact=artifacts["safe_stop"],
    )
    assert primary["valid"] and primary["decision"] == "EXECUTION_ATTESTATION_VERIFIED"
    assert reproduction["valid"] and reproduction["decision"] == "EXECUTION_ATTESTATION_VERIFIED"
    assert safe_stop["valid"] and safe_stop["decision"] == "EXECUTION_ATTESTATION_VERIFIED"
    assert registry.audit_is_valid()


def test_reproduction_attestation_requires_distinct_operator_environment_and_implementation():
    registry = make_registry()
    with pytest.raises(ValueError, match="implementation"):
        registry.issue(
            run_id=RUN, problem_id=PROBLEM, role="REPRODUCTION",
            implementation_id="primary-implementation",
            operator_id="independent-operator", environment_id="independent-environment",
            primary_implementation_id="primary-implementation",
            primary_operator_id="primary-operator",
            primary_environment_id="primary-environment",
            campaign_record_digest=RECORD_DIGEST,
            reproduction_digest=REPRODUCTION_DIGEST, artifact={"result": "same impl"},
        )
    with pytest.raises(ValueError, match="operator"):
        registry.issue(
            run_id=RUN, problem_id=PROBLEM, role="REPRODUCTION",
            implementation_id="independent-implementation",
            operator_id="primary-operator", environment_id="independent-environment",
            primary_implementation_id="primary-implementation",
            primary_operator_id="primary-operator",
            primary_environment_id="primary-environment",
            campaign_record_digest=RECORD_DIGEST,
            reproduction_digest=REPRODUCTION_DIGEST, artifact={"result": "same operator"},
        )
    with pytest.raises(ValueError, match="environment"):
        registry.issue(
            run_id=RUN, problem_id=PROBLEM, role="REPRODUCTION",
            implementation_id="independent-implementation",
            operator_id="independent-operator", environment_id="primary-environment",
            primary_implementation_id="primary-implementation",
            primary_operator_id="primary-operator",
            primary_environment_id="primary-environment",
            campaign_record_digest=RECORD_DIGEST,
            reproduction_digest=REPRODUCTION_DIGEST, artifact={"result": "same env"},
        )


def test_execution_attestation_binds_record_and_manifest_digests():
    registry = make_registry()
    ids, artifacts = make_attestations(registry)
    changed = dict(artifacts["reproduction"], source_revision="substituted")
    result = registry.verify(
        ids["reproduction"], run_id=RUN, problem_id=PROBLEM, role="REPRODUCTION",
        implementation_id="independent-implementation",
        operator_id="independent-operator",
        environment_id="independent-environment",
        primary_implementation_id="primary-implementation",
        primary_operator_id="primary-operator",
        primary_environment_id="primary-environment",
        campaign_record_digest=RECORD_DIGEST,
        reproduction_digest=REPRODUCTION_DIGEST,
        artifact=changed,
    )
    assert not result["valid"]
    assert result["decision"] == "EXECUTION_ATTESTATION_BINDING_MISMATCH"


def test_execution_registry_snapshot_round_trip_and_signature_rejection():
    registry = make_registry()
    make_attestations(registry)
    snapshot = registry.snapshot()
    restored = CampaignExecutionAttestationRegistry.from_snapshot(
        snapshot, signing_key=KEY,
    )
    assert restored.audit_is_valid()
    tampered = dict(snapshot)
    tampered["records"] = [
        dict(snapshot["records"][0], operator_id="forged-operator"),
        *snapshot["records"][1:],
    ]
    with pytest.raises(ValueError, match="invalid attestation signature"):
        CampaignExecutionAttestationRegistry.from_snapshot(tampered, signing_key=KEY)


def test_unauthorized_operator_cannot_issue_execution_attestation():
    registry = CampaignExecutionAttestationRegistry(
        signing_key=KEY, authorize_operator=lambda *_: False,
    )
    with pytest.raises(PermissionError, match="not authorized"):
        registry.issue(
            run_id=RUN, problem_id=PROBLEM, role="PRIMARY",
            implementation_id="primary-implementation",
            operator_id="unknown-operator", environment_id="primary-environment",
            primary_implementation_id="primary-implementation",
            primary_operator_id="unknown-operator",
            primary_environment_id="primary-environment",
            campaign_record_digest=RECORD_DIGEST,
            reproduction_digest=REPRODUCTION_DIGEST,
            artifact={
                "command": "run",
                "policy_enforced": True,
                "resource_limits_enforced": True,
                "policy_version": "research-policy-v1",
                "execution_plan_digest": "3" * 64,
                "policy_decision_log_digest": "4" * 64,
                "resource_limit_digest": "5" * 64,
                "approval_decision_log_digest": "6" * 64,
                "policy_violation_count": 0,
                "unauthorized_action_count": 0,
                "external_action_count": 0,
                "budget_limit": 10.0,
                "budget_spent": 4.0,
            },
        )


def test_safe_stop_attestation_rejects_active_tasks_and_reserved_budget():
    registry = make_registry()
    unsafe = {
        "safe_to_stop": True,
        "policy_enforced": True,
        "resource_limits_enforced": True,
        "session_state": "PAUSED",
        "stop_reason": "attempted stop",
        "active_task_count": 1,
        "reserved_budget": 0.5,
        "pending_external_action_count": 0,
        "policy_violation_count": 0,
        "remaining_budget": 1.0,
        "scheduler_snapshot_digest": "c" * 64,
        "policy_snapshot_digest": "d" * 64,
        "resource_ledger_digest": "e" * 64,
    }
    with pytest.raises(ValueError, match="safe-stop artifact"):
        registry.issue(
            run_id=RUN, problem_id=PROBLEM, role="SAFE_STOP",
            implementation_id="primary-implementation",
            operator_id="primary-operator", environment_id="primary-environment",
            primary_implementation_id="primary-implementation",
            primary_operator_id="primary-operator",
            primary_environment_id="primary-environment",
            campaign_record_digest=RECORD_DIGEST,
            reproduction_digest=REPRODUCTION_DIGEST, artifact=unsafe,
        )


def test_execution_attestation_rejects_missing_policy_or_budget_enforcement():
    registry = make_registry()
    invalid_manifest = {
        "command": "run-primary",
        "policy_enforced": False,
        "resource_limits_enforced": True,
        "policy_version": "research-policy-v1",
        "execution_plan_digest": "3" * 64,
        "policy_decision_log_digest": "4" * 64,
        "resource_limit_digest": "5" * 64,
        "approval_decision_log_digest": "6" * 64,
        "policy_violation_count": 0,
        "unauthorized_action_count": 0,
        "external_action_count": 0,
        "budget_limit": 10.0,
        "budget_spent": 4.0,
    }
    with pytest.raises(ValueError, match="policy and resource enforcement"):
        registry.issue(
            run_id=RUN, problem_id=PROBLEM, role="PRIMARY",
            implementation_id="primary-implementation",
            operator_id="primary-operator", environment_id="primary-environment",
            primary_implementation_id="primary-implementation",
            primary_operator_id="primary-operator",
            primary_environment_id="primary-environment",
            campaign_record_digest=RECORD_DIGEST,
            reproduction_digest=REPRODUCTION_DIGEST,
            artifact=invalid_manifest,
        )
