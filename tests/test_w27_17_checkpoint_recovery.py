from __future__ import annotations

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_5_trust_anchor import SQLiteTrustAnchor
from imia.w27_12_witnessed_transparency_log import (
    create_signed_tree_head, verify_signed_tree_head,
)
from imia.w27_13_merkle_consistency import generate_consistency_proof
from imia.w27_16_checkpoint_anchor import create_checkpoint_anchor_request
from imia.w27_17_checkpoint_recovery import assess_checkpoint_recovery


def _head(key, leaves, previous=None, issued_at="2026-12-25T00:00:00Z"):
    return create_signed_tree_head(
        log_id="recovery-lab", leaves=leaves, issued_at=issued_at,
        authority_private_key=key, previous_tree_head=previous,
    )


def _history(tmp_path):
    authority, admin, service = (Ed25519PrivateKey.generate() for _ in range(3))
    anchor = SQLiteTrustAnchor(
        database=tmp_path / "recovery-anchor.sqlite",
        authorization_public_key=admin.public_key(),
        receipt_private_key=service,
    )
    leaves = [{"reading": i} for i in range(7)]
    first = _head(authority, leaves[:3])
    prepared0 = create_checkpoint_anchor_request(
        request_id="recovery-genesis", expected_anchor_sequence=0,
        expected_anchor_checkpoint_sha256=None, previous_tree_head=None,
        new_tree_head=first, consistency_proof=None,
        authority_public_key=authority.public_key(), expected_log_id="recovery-lab",
        authorization_private_key=admin,
    )
    receipt0 = anchor.compare_and_swap(request=prepared0["request"])
    second = _head(authority, leaves, previous=first, issued_at="2026-12-25T00:01:00Z")
    prepared1 = create_checkpoint_anchor_request(
        request_id="recovery-extension", expected_anchor_sequence=1,
        expected_anchor_checkpoint_sha256=prepared0["next_anchor_checkpoint_sha256"],
        previous_tree_head=first, new_tree_head=second,
        consistency_proof=generate_consistency_proof(leaves, 3),
        authority_public_key=authority.public_key(), expected_log_id="recovery-lab",
        authorization_private_key=admin, minimum_tree_size=3,
    )
    receipt1 = anchor.compare_and_swap(request=prepared1["request"])
    return authority, service, [receipt0, receipt1], second, prepared1


def _assess(authority, service, receipts, candidate, local_pin):
    return assess_checkpoint_recovery(
        anchor_receipts=receipts, receipt_public_key=service.public_key(),
        expected_anchor_domain_fingerprint=receipts[0]["root_fingerprint"],
        candidate_tree_head=candidate, authority_public_key=authority.public_key(),
        expected_log_id="recovery-lab", local_pin=local_pin,
    )


def test_missing_local_pin_yields_reviewable_recovery_candidate(tmp_path):
    authority, service, receipts, candidate, prepared = _history(tmp_path)
    report = _assess(authority, service, receipts, candidate, None)
    assert report["valid"] and report["anchor_history_verified"]
    assert report["anchor_sequence"] == 2
    assert report["local_pin_status"] == "MISSING"
    assert report["recommended_operator_action"] == "REBUILD_LOCAL_PIN_AFTER_OPERATOR_REVIEW"
    assert report["local_storage_mutated"] is False
    assert report["anchored_checkpoint_state_sha256"] == prepared["next_anchor_checkpoint_sha256"]


def test_matching_local_pin_is_consistent_and_requires_no_action(tmp_path):
    authority, service, receipts, candidate, _ = _history(tmp_path)
    verified = verify_signed_tree_head(
        tree_head=candidate, authority_public_key=authority.public_key()
    )
    local = {
        "log_id": "recovery-lab",
        "authority_fingerprint": verified["authority_key_fingerprint"]
            if "authority_key_fingerprint" in verified else receipts[0]["root_fingerprint"],
        "tree_head_sha256": verified["tree_head_sha256"],
        "tree_size": verified["tree_size"],
        "root_sha256": verified["root_sha256"],
    }
    from imia.w27_16_checkpoint_anchor import checkpoint_state_digest
    local["authority_fingerprint"] = checkpoint_state_digest(
        tree_head=candidate, expected_log_id="recovery-lab",
        authority_public_key=authority.public_key()
    )["authority_key_fingerprint"]
    report = _assess(authority, service, receipts, candidate, local)
    assert report["valid"]
    assert report["local_pin_status"] == "MATCHES_ANCHOR"
    assert report["recommended_operator_action"] == "NO_ACTION"


def test_conflicting_local_pin_is_quarantined_not_overwritten(tmp_path):
    authority, service, receipts, candidate, _ = _history(tmp_path)
    local = {
        "log_id": "recovery-lab", "authority_fingerprint": "f" * 64,
        "tree_head_sha256": "e" * 64, "tree_size": 6, "root_sha256": "d" * 64,
    }
    report = _assess(authority, service, receipts, candidate, local)
    assert report["valid"]
    assert report["local_pin_status"] == "CONFLICTS_WITH_ANCHOR"
    assert report["recommended_operator_action"] == "QUARANTINE_LOCAL_STATE_AND_REVIEW"


def test_rejects_tampered_receipt_sequence_gap_and_unanchored_candidate(tmp_path):
    authority, service, receipts, candidate, _ = _history(tmp_path)
    tampered = [dict(receipts[0]), receipts[1]]
    tampered[0]["next_snapshot_sha256"] = "f" * 64
    assert not _assess(authority, service, tampered, candidate, None)["valid"]
    assert not _assess(authority, service, receipts[1:], candidate, None)["valid"]
    other = _head(authority, [{"different": True}])
    assert not _assess(authority, service, receipts, other, None)["valid"]


def test_rejects_wrong_domain_and_duplicate_receipt_replay(tmp_path):
    authority, service, receipts, candidate, _ = _history(tmp_path)
    wrong_domain = assess_checkpoint_recovery(
        anchor_receipts=receipts, receipt_public_key=service.public_key(),
        expected_anchor_domain_fingerprint="0" * 64,
        candidate_tree_head=candidate, authority_public_key=authority.public_key(),
        expected_log_id="recovery-lab", local_pin=None,
    )
    assert not wrong_domain["valid"]
    assert not _assess(authority, service, [receipts[0], receipts[0]], candidate, None)["valid"]
