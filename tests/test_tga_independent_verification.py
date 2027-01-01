import copy
import hashlib
import json

import pytest

from imia.tga_authorization import (
    authorization_signing_payload,
    create_tga_authorization_receipt,
)
from imia.tga_dry_run import simulate_transformation_plan
from imia.tga_independent_verification import (
    TgaIndependentVerificationError,
    create_independent_verification_receipt,
    independent_verification_signing_payload,
    validate_independent_verification_receipt,
)
from imia.tga_transformation_plan import create_transformation_plan

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def _key():
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw,
    )
    return private, public, hashlib.sha256(public).hexdigest()


def _plan():
    return create_transformation_plan(
        plan_id="m27-plan", parent_gap_id="gap-m27",
        source_state_digest="a" * 64, target_state_digest="b" * 64,
        source_gap_digest="c" * 64, preconditions=["source current"],
        postconditions=["target invariant"], dependencies=[],
        resource_budget={"time_seconds": 20, "max_operations": 5, "max_memory_mb": 64},
        risk_level="MODERATE",
    )


def _evidence(plan):
    return simulate_transformation_plan(
        plan, [{
            "operation_id": "op-1", "dependencies": [],
            "estimated_time_seconds": 2, "estimated_operation_count": 1,
            "estimated_memory_mb": 8,
        }], simulator_id="static-estimator", simulator_version="1",
    )


def _registry(tmp_path):
    auth_private, auth_public, auth_id = _key()
    verifier_private, verifier_public, verifier_id = _key()
    path = tmp_path / "trusted-reviewer-keys.json"
    path.write_text(json.dumps({
        "schema": "imia.trusted_reviewer_keys.v1",
        "keys": [
            {
                "key_id": auth_id, "reviewer_full_name": "Authorizing Reviewer",
                "public_key_hex": auth_public.hex(), "status": "ACTIVE",
                "valid_from": "2026-01-01T00:00:00Z",
                "valid_until": "2028-01-01T00:00:00Z", "revoked_at": None,
            },
            {
                "key_id": verifier_id, "reviewer_full_name": "Independent Reviewer",
                "public_key_hex": verifier_public.hex(), "status": "ACTIVE",
                "valid_from": "2026-01-01T00:00:00Z",
                "valid_until": "2028-01-01T00:00:00Z", "revoked_at": None,
            },
        ],
    }), encoding="utf-8")
    return path, auth_private, auth_id, verifier_private, verifier_id


def _authorization(plan, evidence, private, key_id, path):
    fields = {
        "authorization_id": "auth-m27",
        "plan_digest": plan["plan_digest"],
        "dry_run_digest": evidence["simulation_digest"],
        "decision": "APPROVE_PLAN",
        "authorized_by": "Authorizing Reviewer",
        "issued_at": "2026-12-31T00:00:00Z",
        "expires_at": "2027-01-03T00:00:00Z",
    }
    signature = private.sign(authorization_signing_payload(**fields)).hex()
    return create_tga_authorization_receipt(
        plan, evidence,
        authorization_id=fields["authorization_id"],
        decision=fields["decision"],
        authorized_by=fields["authorized_by"],
        key_id=key_id,
        signature_hex=signature,
        issued_at=fields["issued_at"],
        expires_at=fields["expires_at"],
        verification_time="2027-01-01T00:00:00Z",
        registry_path=path,
    )


def _verification(plan, evidence, auth, private, key_id):
    fields = {
        "verification_id": "verify-m27",
        "plan_digest": plan["plan_digest"],
        "dry_run_digest": evidence["simulation_digest"],
        "authorization_receipt_digest": auth["receipt_digest"],
        "verified_by": "Independent Reviewer",
        "issued_at": "2027-01-01T00:00:00Z",
    }
    signature = private.sign(independent_verification_signing_payload(**fields)).hex()
    return fields, signature, key_id


def test_independent_verifier_reproduces_and_signs_exact_evidence(tmp_path):
    plan, evidence = _plan(), None
    evidence = _evidence(plan)
    path, auth_private, auth_id, verifier_private, verifier_id = _registry(tmp_path)
    auth = _authorization(plan, evidence, auth_private, auth_id, path)
    fields, signature, key_id = _verification(plan, evidence, auth, verifier_private, verifier_id)
    receipt = create_independent_verification_receipt(
        plan, evidence, auth, verification_id=fields["verification_id"],
        verified_by=fields["verified_by"], verifier_key_id=key_id,
        verifier_signature_hex=signature, issued_at=fields["issued_at"],
        verification_time="2027-01-01T01:00:00Z", registry_path=path,
    )
    assert receipt["result"] == "INDEPENDENTLY_REPRODUCED"
    assert all(value == "PASS" for value in receipt["checks"].values())
    assert receipt["execution"] == "NOT_AUTHORIZED"
    assert receipt["tect_x_decision"] == "NOT_ISSUED"
    assert validate_independent_verification_receipt(
        receipt, plan, evidence, auth, registry_path=path,
        verification_time="2027-01-01T01:00:00Z",
    ) == []


def test_plan_or_dry_run_tampering_fails_independent_reproduction(tmp_path):
    plan, evidence = _plan(), None
    evidence = _evidence(plan)
    path, auth_private, auth_id, verifier_private, verifier_id = _registry(tmp_path)
    auth = _authorization(plan, evidence, auth_private, auth_id, path)
    fields, signature, key_id = _verification(plan, evidence, auth, verifier_private, verifier_id)
    altered = copy.deepcopy(evidence)
    altered["estimated_resources"]["time_seconds"] += 1
    with pytest.raises(TgaIndependentVerificationError, match="independent dry-run reproduction"):
        create_independent_verification_receipt(
            plan, altered, auth, verification_id=fields["verification_id"],
            verified_by=fields["verified_by"], verifier_key_id=key_id,
            verifier_signature_hex=signature, issued_at=fields["issued_at"],
            verification_time="2027-01-01T01:00:00Z", registry_path=path,
        )


def test_receipt_can_be_revalidated_at_a_later_current_time(tmp_path):
    plan, evidence = _plan(), None
    evidence = _evidence(plan)
    path, auth_private, auth_id, verifier_private, verifier_id = _registry(tmp_path)
    auth = _authorization(plan, evidence, auth_private, auth_id, path)
    fields, signature, key_id = _verification(plan, evidence, auth, verifier_private, verifier_id)
    receipt = create_independent_verification_receipt(
        plan, evidence, auth, verification_id=fields["verification_id"],
        verified_by=fields["verified_by"], verifier_key_id=key_id,
        verifier_signature_hex=signature, issued_at=fields["issued_at"],
        verification_time="2027-01-01T01:00:00Z", registry_path=path,
    )
    assert validate_independent_verification_receipt(
        receipt, plan, evidence, auth, registry_path=path,
        verification_time="2027-01-01T02:00:00Z",
    ) == []


def test_authorizer_cannot_be_the_independent_verifier(tmp_path):
    plan, evidence = _plan(), None
    evidence = _evidence(plan)
    path, auth_private, auth_id, verifier_private, verifier_id = _registry(tmp_path)
    auth = _authorization(plan, evidence, auth_private, auth_id, path)
    fields = {
        "verification_id": "verify-m27", "plan_digest": plan["plan_digest"],
        "dry_run_digest": evidence["simulation_digest"],
        "authorization_receipt_digest": auth["receipt_digest"],
        "verified_by": "Authorizing Reviewer", "issued_at": "2027-01-01T00:00:00Z",
    }
    signature = auth_private.sign(independent_verification_signing_payload(**fields)).hex()
    with pytest.raises(TgaIndependentVerificationError, match="distinct"):
        create_independent_verification_receipt(
            plan, evidence, auth, verification_id=fields["verification_id"],
            verified_by=fields["verified_by"], verifier_key_id=auth_id,
            verifier_signature_hex=signature, issued_at=fields["issued_at"],
            verification_time="2027-01-01T01:00:00Z", registry_path=path,
        )


def test_rejected_authorization_cannot_be_independently_accepted(tmp_path):
    plan, evidence = _plan(), None
    evidence = _evidence(plan)
    path, auth_private, auth_id, verifier_private, verifier_id = _registry(tmp_path)
    fields = {
        "authorization_id": "auth-m27", "plan_digest": plan["plan_digest"],
        "dry_run_digest": evidence["simulation_digest"], "decision": "REJECT_PLAN",
        "authorized_by": "Authorizing Reviewer", "issued_at": "2026-12-31T00:00:00Z",
        "expires_at": "2027-01-03T00:00:00Z",
    }
    signature = auth_private.sign(authorization_signing_payload(**fields)).hex()
    auth = create_tga_authorization_receipt(
        plan, evidence,
        authorization_id=fields["authorization_id"],
        decision=fields["decision"],
        authorized_by=fields["authorized_by"],
        key_id=auth_id,
        signature_hex=signature,
        issued_at=fields["issued_at"],
        expires_at=fields["expires_at"],
        verification_time="2027-01-01T00:00:00Z",
        registry_path=path,
    )
    vf, sig, vid = _verification(plan, evidence, auth, verifier_private, verifier_id)
    with pytest.raises(TgaIndependentVerificationError, match="approved plan"):
        create_independent_verification_receipt(
            plan, evidence, auth, verification_id=vf["verification_id"],
            verified_by=vf["verified_by"], verifier_key_id=vid,
            verifier_signature_hex=sig, issued_at=vf["issued_at"],
            verification_time="2027-01-01T01:00:00Z", registry_path=path,
        )


def test_verification_receipt_tampering_and_revocation_fail_closed(tmp_path):
    plan, evidence = _plan(), None
    evidence = _evidence(plan)
    path, auth_private, auth_id, verifier_private, verifier_id = _registry(tmp_path)
    auth = _authorization(plan, evidence, auth_private, auth_id, path)
    fields, signature, key_id = _verification(plan, evidence, auth, verifier_private, verifier_id)
    receipt = create_independent_verification_receipt(
        plan, evidence, auth, verification_id=fields["verification_id"],
        verified_by=fields["verified_by"], verifier_key_id=key_id,
        verifier_signature_hex=signature, issued_at=fields["issued_at"],
        verification_time="2027-01-01T01:00:00Z", registry_path=path,
    )
    forged = copy.deepcopy(receipt)
    forged["checks"]["plan_integrity"] = "FAIL"
    assert validate_independent_verification_receipt(
        forged, plan, evidence, auth, registry_path=path,
        verification_time="2027-01-01T01:00:00Z",
    )
    registry = json.loads(path.read_text(encoding="utf-8"))
    registry["keys"][1]["revoked_at"] = "2027-01-01T00:30:00Z"
    path.write_text(json.dumps(registry), encoding="utf-8")
    assert validate_independent_verification_receipt(
        receipt, plan, evidence, auth, registry_path=path,
        verification_time="2027-01-01T01:00:00Z",
    )


def test_unknown_receipt_fields_and_authority_escalation_are_rejected(tmp_path):
    plan, evidence = _plan(), None
    evidence = _evidence(plan)
    path, auth_private, auth_id, verifier_private, verifier_id = _registry(tmp_path)
    auth = _authorization(plan, evidence, auth_private, auth_id, path)
    fields, signature, key_id = _verification(plan, evidence, auth, verifier_private, verifier_id)
    receipt = create_independent_verification_receipt(
        plan, evidence, auth, verification_id=fields["verification_id"],
        verified_by=fields["verified_by"], verifier_key_id=key_id,
        verifier_signature_hex=signature, issued_at=fields["issued_at"],
        verification_time="2027-01-01T01:00:00Z", registry_path=path,
    )
    forged = copy.deepcopy(receipt)
    forged["execution"] = "AUTHORIZED"
    assert validate_independent_verification_receipt(
        forged, plan, evidence, auth, registry_path=path,
        verification_time="2027-01-01T01:00:00Z",
    )
