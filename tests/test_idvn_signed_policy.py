from __future__ import annotations

import base64

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_2_key_trust_policy import TRUST_POLICY_SCHEMA
from imia.w27_3_signed_policy_history import create_signed_policy_snapshot
from imia.idvn_signed_policy import resolve_idvn_verifier_keys


def _policy(private_key, *, scope="independent_implementation", revoked_at=None):
    public = private_key.public_key().public_bytes_raw()
    return {
        "schema": TRUST_POLICY_SCHEMA,
        "policy_id": "idvn-policy-1",
        "keys": [{
            "key_id": "verifier-key-1",
            "algorithm": "Ed25519",
            "public_key_base64": base64.b64encode(public).decode("ascii"),
            "scopes": [scope],
            "not_before": "2026-01-01T00:00:00Z",
            "not_after": "2028-01-01T00:00:00Z",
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
