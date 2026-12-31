from __future__ import annotations

import base64

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.idvn_signed_policy import (
    assess_discovery_network_with_persisted_signed_policy,
    resolve_idvn_verifier_keys,
)
from imia.idvn_signed_policy_state import accept_idvn_policy_successor
from imia.w27_2_key_trust_policy import TRUST_POLICY_SCHEMA
from imia.w27_3_signed_policy_history import create_signed_policy_snapshot


def _policy(private_key, *, scope="independent_implementation", revoked_at=None, not_before="2026-01-01T00:00:00Z", not_after="2028-01-01T00:00:00Z"):
    public = private_key.public_key().public_bytes_raw()
    return {
        "schema": TRUST_POLICY_SCHEMA,
        "policy_id": "idvn-policy-1",
        "keys": [{
            "key_id": "verifier-key-1",
            "algorithm": "Ed25519",
            "public_key_base64": base64.b64encode(public).decode("ascii"),
            "scopes": [scope],
            "not_before": not_before,
            "not_after": not_after,
            "revoked_at": revoked_at,
        }],
    }


def _snapshot(root, policy, sequence=1, previous=None):
    return create_signed_policy_snapshot(
        policy=policy, sequence=sequence,
        issued_at="2026-12-29T00:00:00Z",
        expires_at="2027-12-31T00:00:00Z",
        root_private_key=root,
        previous_snapshot_sha256=previous,
    )


def _evidence():
    return [{
        "evidence_id": "evidence-1",
        "lane": "independent_implementation",
        "signed_receipt": {"verifier_key_id": "verifier-key-1"},
    }]


def test_resolves_key_only_from_root_signed_policy_for_idvn_scope():
    root = Ed25519PrivateKey.generate()
    verifier = Ed25519PrivateKey.generate()
    snapshot = _snapshot(root, _policy(verifier))
    result = resolve_idvn_verifier_keys(
        evidence_records=_evidence(), signed_policy_snapshots=[snapshot],
        trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
    )
    assert result["valid"]
    assert result["resolved_key_ids"] == ["verifier-key-1"]
    assert result["trusted_public_keys"]["verifier-key-1"] == verifier.public_key().public_bytes_raw()
    assert result["anti_rollback_state_persisted"] is False


def test_rejects_wrong_lane_scope_and_missing_policy_key():
    root = Ed25519PrivateKey.generate()
    verifier = Ed25519PrivateKey.generate()
    snapshot = _snapshot(root, _policy(verifier, scope="reproduction_attestation"))
    result = resolve_idvn_verifier_keys(
        evidence_records=_evidence(), signed_policy_snapshots=[snapshot],
        trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
    )
    assert not result["valid"]
    assert any("not authorized" in error for error in result["errors"])


def test_rejects_revoked_expired_and_not_yet_valid_keys():
    root = Ed25519PrivateKey.generate()
    verifier = Ed25519PrivateKey.generate()
    revoked = _snapshot(root, _policy(verifier, revoked_at="2026-12-29T12:00:00Z"))
    result = resolve_idvn_verifier_keys(
        evidence_records=_evidence(), signed_policy_snapshots=[revoked],
        trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
    )
    assert not result["valid"]
    assert any("revoked" in error for error in result["errors"])


def test_rejects_invalid_root_signature_and_rollback_history():
    root = Ed25519PrivateKey.generate()
    verifier = Ed25519PrivateKey.generate()
    snapshot = _snapshot(root, _policy(verifier))
    other_root = Ed25519PrivateKey.generate()
    result = resolve_idvn_verifier_keys(
        evidence_records=_evidence(), signed_policy_snapshots=[snapshot],
        trusted_root_public_key=other_root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
    )
    assert not result["valid"]
    assert result["trusted_public_keys"] == {}



def test_minimum_sequence_is_checked_after_verifying_complete_history():
    root = Ed25519PrivateKey.generate()
    verifier = Ed25519PrivateKey.generate()
    snapshot = _snapshot(root, _policy(verifier))
    result = resolve_idvn_verifier_keys(
        evidence_records=_evidence(), signed_policy_snapshots=[snapshot],
        trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
        minimum_sequence=2,
    )
    assert not result["valid"]
    assert any("below minimum_sequence" in error for error in result["errors"])


def test_rejects_key_outside_activation_and_expiry_window():
    root = Ed25519PrivateKey.generate()
    verifier = Ed25519PrivateKey.generate()
    future = _snapshot(root, _policy(verifier, not_before="2027-01-01T00:00:00Z"))
    result = resolve_idvn_verifier_keys(
        evidence_records=_evidence(), signed_policy_snapshots=[future],
        trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
    )
    assert not result["valid"]
    assert any("not yet valid" in error for error in result["errors"])

    expired = _snapshot(root, _policy(verifier, not_after="2026-12-29T00:00:00Z"))
    result = resolve_idvn_verifier_keys(
        evidence_records=_evidence(), signed_policy_snapshots=[expired],
        trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
    )
    assert not result["valid"]
    assert any("expired" in error for error in result["errors"])



def test_persisted_assessment_blocks_when_external_policy_pin_is_stale(tmp_path):
    root = Ed25519PrivateKey.generate()
    verifier = Ed25519PrivateKey.generate()
    snapshot = _snapshot(root, _policy(verifier))
    database = tmp_path / "policy.sqlite3"
    accepted = accept_idvn_policy_successor(
        database=database, snapshots=[snapshot],
        trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
        pinned_sequence=0, pinned_snapshot_sha256=None,
    )
    assert accepted["accepted"]
    result = assess_discovery_network_with_persisted_signed_policy(
        {}, [], required_lanes=[], gateway=None, dossier_digest="a" * 64,
        signed_policy_snapshots=[snapshot],
        trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
        policy_state_database=str(database),
        pinned_policy_sequence=0,
        pinned_policy_snapshot_sha256=None,
    )
    assert result["status"] == "BLOCKED"
    assert result["durable_anti_rollback_verified"] is False
    assert result["claim_accepted"] is False
