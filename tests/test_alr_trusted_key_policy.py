from __future__ import annotations

import copy

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.alr_trusted_key_policy import (
    ALRTrustPolicyError, ZERO_DIGEST, authorize_alr_signer,
    create_alr_key_entry, create_alr_trust_policy, transition_alr_key_entry,
    verify_alr_digest_signature, verify_alr_trust_policy,
)


def _fixture():
    authority = Ed25519PrivateKey.generate()
    signer = Ed25519PrivateKey.generate()
    entry = create_alr_key_entry(
        policy_id="lab-policy", key_id="lab-signer-01",
        signer_private_key=signer, scopes=["alr:evidence:sign"],
        not_before="2026-01-01T00:00:00Z", not_after="2028-01-01T00:00:00Z",
    )
    policy = create_alr_trust_policy(
        policy_id="lab-policy", generation=1, previous_digest=ZERO_DIGEST,
        issued_at="2026-12-29T00:00:00Z", entries=[entry],
        authority_private_key=authority,
    )
    return authority, signer, entry, policy


def test_signed_policy_and_key_proof_of_possession_verify():
    authority, _, _, policy = _fixture()
    result = verify_alr_trust_policy(policy=policy, authority_public_key=authority.public_key())
    assert result["valid"] is True
    assert result["generation"] == 1
    assert result["external_anti_rollback_anchor_required"] is True


def test_new_key_proof_does_not_replace_authority_admission():
    authority, signer, entry, policy = _fixture()
    other_authority = Ed25519PrivateKey.generate()
    assert verify_alr_trust_policy(policy=policy, authority_public_key=other_authority.public_key())["valid"] is False
    authorization = authorize_alr_signer(
        policy=policy, authority_public_key=authority.public_key(), key_id="lab-signer-01",
        required_scope="alr:evidence:sign", verification_time="2026-12-29T00:00:00Z",
    )
    assert authorization["authorized"] is True


def test_role_scope_denial_is_fail_closed():
    authority, _, _, policy = _fixture()
    result = authorize_alr_signer(
        policy=policy, authority_public_key=authority.public_key(), key_id="lab-signer-01",
        required_scope="alr:policy:approve", verification_time="2026-12-29T00:00:00Z",
    )
    assert result["authorized"] is False
    assert "scope" in result["errors"][0]


def test_policy_tampering_and_wrong_predecessor_are_rejected():
    authority, _, _, policy = _fixture()
    altered = copy.deepcopy(policy)
    altered["generation"] = 2
    assert not verify_alr_trust_policy(policy=altered, authority_public_key=authority.public_key())["valid"]
    assert not verify_alr_trust_policy(
        policy=policy, authority_public_key=authority.public_key(),
        expected_previous_digest="f" * 64,
    )["valid"]


def test_retirement_blocks_new_use_but_allows_explicit_historical_check():
    authority, _, entry, policy = _fixture()
    retired = transition_alr_key_entry(
        entry, new_status="RETIRED", effective_at="2026-12-30T00:00:00Z",
        reason="planned key rotation",
    )
    successor = create_alr_trust_policy(
        policy_id="lab-policy", generation=2, previous_digest=policy["policy_digest_sha256"],
        issued_at="2026-12-30T00:01:00Z", entries=[retired],
        authority_private_key=authority,
    )
    denied = authorize_alr_signer(
        policy=successor, authority_public_key=authority.public_key(), key_id="lab-signer-01",
        required_scope="alr:evidence:sign", verification_time="2026-12-30T00:02:00Z",
    )
    assert denied["authorized"] is False
    historical = authorize_alr_signer(
        policy=successor, authority_public_key=authority.public_key(), key_id="lab-signer-01",
        required_scope="alr:evidence:sign", verification_time="2026-12-29T12:00:00Z",
        historical=True,
    )
    assert historical["authorized"] is True
    assert historical["historical_status_evaluation"] is True


def test_revocation_blocks_post_boundary_even_in_historical_mode():
    authority, _, entry, policy = _fixture()
    revoked = transition_alr_key_entry(
        entry, new_status="REVOKED", effective_at="2026-12-28T00:00:00Z",
        reason="suspected compromise",
    )
    successor = create_alr_trust_policy(
        policy_id="lab-policy", generation=2, previous_digest=policy["policy_digest_sha256"],
        issued_at="2026-12-29T00:00:00Z", entries=[revoked],
        authority_private_key=authority,
    )
    result = authorize_alr_signer(
        policy=successor, authority_public_key=authority.public_key(), key_id="lab-signer-01",
        required_scope="alr:evidence:sign", verification_time="2026-12-29T00:00:00Z",
        historical=True,
    )
    assert result["authorized"] is False


def test_rotation_uses_new_id_and_successor_snapshot():
    authority, signer, entry, policy = _fixture()
    new_signer = Ed25519PrivateKey.generate()
    replacement = create_alr_key_entry(
        policy_id="lab-policy", key_id="lab-signer-02", signer_private_key=new_signer,
        scopes=["alr:evidence:sign"], not_before="2026-12-30T00:00:00Z",
        not_after="2028-01-01T00:00:00Z",
    )
    retired = transition_alr_key_entry(
        entry, new_status="RETIRED", effective_at="2026-12-30T00:00:00Z",
        reason="routine rotation",
    )
    successor = create_alr_trust_policy(
        policy_id="lab-policy", generation=2, previous_digest=policy["policy_digest_sha256"],
        issued_at="2026-12-30T00:00:00Z", entries=[retired, replacement],
        authority_private_key=authority,
    )
    assert verify_alr_trust_policy(
        policy=successor, authority_public_key=authority.public_key(),
        minimum_generation=2, expected_previous_digest=policy["policy_digest_sha256"],
    )["valid"] is True
    assert authorize_alr_signer(
        policy=successor, authority_public_key=authority.public_key(), key_id="lab-signer-02",
        required_scope="alr:evidence:sign", verification_time="2026-12-30T00:01:00Z",
    )["authorized"] is True


def test_detached_signature_requires_policy_authorization():
    authority, signer, _, policy = _fixture()
    digest = "a" * 64
    signature = signer.sign(digest.encode("ascii"))
    authorization = authorize_alr_signer(
        policy=policy, authority_public_key=authority.public_key(), key_id="lab-signer-01",
        required_scope="alr:evidence:sign", verification_time="2026-12-29T00:00:00Z",
    )
    result = verify_alr_digest_signature(
        bundle_content_digest=digest,
        signature_base64=__import__("base64").b64encode(signature).decode("ascii"),
        authorization=authorization,
    )
    assert result["valid"] is True
    assert result["scientific_truth_established"] is False


def test_invalid_proof_of_possession_and_invalid_lifecycle_rejected():
    authority, _, entry, policy = _fixture()
    changed = copy.deepcopy(policy)
    changed["entries"][0]["proof_of_possession"] = "eA=="
    assert not verify_alr_trust_policy(
        policy=changed, authority_public_key=authority.public_key()
    )["valid"]
    with pytest.raises(ALRTrustPolicyError, match="only an active"):
        transition_alr_key_entry(
            transition_alr_key_entry(entry, new_status="REVOKED",
                effective_at="2026-12-29T00:00:00Z", reason="incident"),
            new_status="RETIRED", effective_at="2026-12-30T00:00:00Z", reason="later",
        )
