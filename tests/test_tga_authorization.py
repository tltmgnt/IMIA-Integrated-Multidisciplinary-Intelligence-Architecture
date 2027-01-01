import copy
import hashlib
import json

import pytest

from imia.tga_dry_run import simulate_transformation_plan
from imia.tga_transformation_plan import create_transformation_plan
from imia.tga_authorization import (
    TgaAuthorizationError,
    authorization_signing_payload,
    create_tga_authorization_receipt,
    validate_tga_authorization_receipt,
)

crypto = pytest.importorskip("cryptography")
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def make_plan(*, target_state_digest="b" * 64):
    return create_transformation_plan(
        plan_id="plan-auth-1", parent_gap_id="gap-auth-1",
        source_state_digest="a" * 64, target_state_digest=target_state_digest,
        source_gap_digest="c" * 64, preconditions=["source is current"],
        postconditions=["target invariant holds"], dependencies=[],
        resource_budget={"time_seconds": 20, "max_operations": 5, "max_memory_mb": 64},
        risk_level="MODERATE",
    )


def make_evidence(plan):
    return simulate_transformation_plan(
        plan, [{
            "operation_id": "op-1", "dependencies": [],
            "estimated_time_seconds": 2, "estimated_operation_count": 1,
            "estimated_memory_mb": 8,
        }], simulator_id="static-estimator", simulator_version="1",
    )


def setup_registry(tmp_path):
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    key_id = hashlib.sha256(public).hexdigest()
    registry = {
        "schema": "imia.trusted_reviewer_keys.v1",
        "keys": [{
            "key_id": key_id, "reviewer_full_name": "Independent Reviewer",
            "public_key_hex": public.hex(), "status": "ACTIVE",
            "valid_from": "2026-01-01T00:00:00Z",
            "valid_until": "2028-01-01T00:00:00Z", "revoked_at": None,
        }],
    }
    path = tmp_path / "registry.json"
    path.write_text(json.dumps(registry), encoding="utf-8")
    return private, key_id, path


def signed_receipt_inputs(private, key_id, plan, evidence, decision="APPROVE_PLAN"):
    fields = dict(
        authorization_id="auth-001", plan_digest=plan["plan_digest"],
        dry_run_digest=evidence["simulation_digest"], decision=decision,
        authorized_by="Independent Reviewer", issued_at="2026-12-31T00:00:00Z",
        expires_at="2027-01-02T00:00:00Z",
    )
    signature = private.sign(authorization_signing_payload(**fields)).hex()
    return {
        "authorization_id": fields["authorization_id"], "decision": decision,
        "authorized_by": fields["authorized_by"], "key_id": key_id,
        "signature_hex": signature, "issued_at": fields["issued_at"],
        "expires_at": fields["expires_at"], "verification_time": "2027-01-01T00:00:00Z",
    }


def create(private, key_id, path, plan, evidence, **overrides):
    args = signed_receipt_inputs(private, key_id, plan, evidence)
    args.update(overrides)
    return create_tga_authorization_receipt(
        plan, evidence, **args, registry_path=path,
    )


def test_signed_authorization_binds_exact_plan_and_dry_run_without_execution(tmp_path):
    plan = make_plan()
    evidence = make_evidence(plan)
    private, key_id, path = setup_registry(tmp_path)
    receipt = create(private, key_id, path, plan, evidence)
    assert receipt["authorization_status"] == "APPROVED_BOUND"
    assert receipt["plan_digest"] == plan["plan_digest"]
    assert receipt["dry_run_digest"] == evidence["simulation_digest"]
    assert receipt["execution"] == "NOT_AUTHORIZED"
    assert receipt["tect_x_decision"] == "NOT_ISSUED"
    assert validate_tga_authorization_receipt(
        receipt, plan, evidence, registry_path=path,
        verification_time="2027-01-01T00:00:00Z",
    ) == []


def test_rejection_is_signed_and_never_promoted_to_approval(tmp_path):
    plan, evidence = make_plan(), None
    evidence = make_evidence(plan)
    private, key_id, path = setup_registry(tmp_path)
    args = signed_receipt_inputs(private, key_id, plan, evidence, "REJECT_PLAN")
    receipt = create_tga_authorization_receipt(
        plan, evidence, **args, registry_path=path,
    )
    assert receipt["authorization_status"] == "REJECTED_BOUND"


def test_plan_or_dry_run_substitution_is_rejected(tmp_path):
    plan = make_plan()
    evidence = make_evidence(plan)
    private, key_id, path = setup_registry(tmp_path)
    receipt = create(private, key_id, path, plan, evidence)
    changed = make_plan(target_state_digest="d" * 64)
    assert validate_tga_authorization_receipt(
        receipt, changed, make_evidence(changed), registry_path=path,
        verification_time="2027-01-01T00:00:00Z",
    )



def test_key_must_be_valid_at_claimed_authorization_issuance(tmp_path):
    plan = make_plan()
    evidence = make_evidence(plan)
    private, key_id, path = setup_registry(tmp_path)
    registry = json.loads(path.read_text())
    registry["keys"][0]["valid_from"] = "2027-01-01T00:00:00Z"
    path.write_text(json.dumps(registry))
    args = signed_receipt_inputs(private, key_id, plan, evidence)
    with pytest.raises(TgaAuthorizationError, match="validity interval"):
        create_tga_authorization_receipt(plan, evidence, **args, registry_path=path)


def test_tampered_signature_and_unknown_key_fail_closed(tmp_path):
    plan = make_plan()
    evidence = make_evidence(plan)
    private, key_id, path = setup_registry(tmp_path)
    args = signed_receipt_inputs(private, key_id, plan, evidence)
    args["signature_hex"] = "0" * 128
    with pytest.raises(TgaAuthorizationError, match="signature"):
        create_tga_authorization_receipt(plan, evidence, **args, registry_path=path)
    args = signed_receipt_inputs(private, key_id, plan, evidence)
    args["key_id"] = "f" * 64
    with pytest.raises(TgaAuthorizationError, match="unknown"):
        create_tga_authorization_receipt(plan, evidence, **args, registry_path=path)


def test_expired_authorization_and_revoked_key_fail_closed(tmp_path):
    plan = make_plan()
    evidence = make_evidence(plan)
    private, key_id, path = setup_registry(tmp_path)
    args = signed_receipt_inputs(private, key_id, plan, evidence)
    args["verification_time"] = "2027-01-03T00:00:00Z"
    with pytest.raises(TgaAuthorizationError, match="validity interval"):
        create_tga_authorization_receipt(plan, evidence, **args, registry_path=path)
    registry = json.loads(path.read_text())
    registry["keys"][0]["revoked_at"] = "2026-12-31T12:00:00Z"
    path.write_text(json.dumps(registry))
    args = signed_receipt_inputs(private, key_id, plan, evidence)
    with pytest.raises(TgaAuthorizationError, match="revoked"):
        create_tga_authorization_receipt(plan, evidence, **args, registry_path=path)


def test_unknown_fields_and_authority_escalation_are_rejected(tmp_path):
    plan = make_plan()
    evidence = make_evidence(plan)
    private, key_id, path = setup_registry(tmp_path)
    receipt = create(private, key_id, path, plan, evidence)
    forged = copy.deepcopy(receipt)
    forged["execution"] = "AUTHORIZED"
    assert validate_tga_authorization_receipt(
        forged, plan, evidence, registry_path=path,
        verification_time="2027-01-01T00:00:00Z",
    )
    forged = copy.deepcopy(receipt)
    forged["extra"] = True
    assert validate_tga_authorization_receipt(
        forged, plan, evidence, registry_path=path,
        verification_time="2027-01-01T00:00:00Z",
    )


def test_approval_fails_closed_for_over_budget_dry_run(tmp_path):
    plan = make_plan()
    private, key_id, path = setup_registry(tmp_path)
    evidence = simulate_transformation_plan(
        plan, [{
            "operation_id": "op-1", "dependencies": [],
            "estimated_time_seconds": 30, "estimated_operation_count": 1,
            "estimated_memory_mb": 8,
        }], simulator_id="static-estimator", simulator_version="1",
    )
    assert evidence["status"] == "BUDGET_EXCEEDED"
    args = signed_receipt_inputs(private, key_id, plan, evidence)
    with pytest.raises(TgaAuthorizationError, match="within-budget static dry-run"):
        create_tga_authorization_receipt(plan, evidence, **args, registry_path=path)
