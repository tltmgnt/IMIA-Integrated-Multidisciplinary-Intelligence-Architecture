from __future__ import annotations

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_5_trust_anchor import SQLiteTrustAnchor
from imia.w27_12_witnessed_transparency_log import create_signed_tree_head
from imia.w27_16_checkpoint_anchor import create_checkpoint_anchor_request
from imia.w27_18_anchor_quorum import assess_checkpoint_anchor_quorum


def _make_witness(tmp_path, witness_id, authority, tree_head):
    admin, service = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    anchor = SQLiteTrustAnchor(
        database=tmp_path / f"{witness_id}.sqlite",
        authorization_public_key=admin.public_key(),
        receipt_private_key=service,
    )
    prepared = create_checkpoint_anchor_request(
        request_id=f"{witness_id}-genesis", expected_anchor_sequence=0,
        expected_anchor_checkpoint_sha256=None, previous_tree_head=None,
        new_tree_head=tree_head, consistency_proof=None,
        authority_public_key=authority.public_key(), expected_log_id="quorum-lab",
        authorization_private_key=admin,
    )
    receipt = anchor.compare_and_swap(request=prepared["request"])
    return {
        "witness_id": witness_id,
        "receipt_public_key": service.public_key(),
        "anchor_receipts": [receipt],
    }, service


def _fixture(tmp_path):
    authority = Ed25519PrivateKey.generate()
    tree_head = create_signed_tree_head(
        log_id="quorum-lab", leaves=[{"sample": 1}, {"sample": 2}],
        issued_at="2026-12-25T00:00:00Z", authority_private_key=authority,
    )
    first, _ = _make_witness(tmp_path, "witness-a", authority, tree_head)
    second, _ = _make_witness(tmp_path, "witness-b", authority, tree_head)
    from imia.w27_16_checkpoint_anchor import checkpoint_anchor_domain
    domain = checkpoint_anchor_domain(
        log_id="quorum-lab", authority_public_key=authority.public_key()
    )
    return authority, tree_head, domain, first, second


def test_two_distinct_witness_keys_reach_quorum(tmp_path):
    authority, head, domain, first, second = _fixture(tmp_path)
    result = assess_checkpoint_anchor_quorum(
        witnesses=[first, second], threshold=2, candidate_tree_head=head,
        authority_public_key=authority.public_key(), expected_log_id="quorum-lab",
        expected_anchor_domain_fingerprint=domain,
    )
    assert result["valid"] and result["quorum_reached"]
    assert result["valid_witness_count"] == 2
    assert result["distinct_receipt_signing_keys"] == 2
    assert result["operator_or_infrastructure_independence_established"] is False


def test_invalid_witness_is_excluded_and_threshold_is_enforced(tmp_path):
    authority, head, domain, first, second = _fixture(tmp_path)
    broken = dict(second, anchor_receipts=[])
    result = assess_checkpoint_anchor_quorum(
        witnesses=[first, broken], threshold=2, candidate_tree_head=head,
        authority_public_key=authority.public_key(), expected_log_id="quorum-lab",
        expected_anchor_domain_fingerprint=domain,
    )
    assert not result["valid"]
    assert result["valid_witness_count"] == 1


def test_duplicate_key_or_witness_identity_fails_closed(tmp_path):
    authority, head, domain, first, second = _fixture(tmp_path)
    duplicate_key = dict(second, receipt_public_key=first["receipt_public_key"])
    args = dict(
        threshold=2, candidate_tree_head=head,
        authority_public_key=authority.public_key(), expected_log_id="quorum-lab",
        expected_anchor_domain_fingerprint=domain,
    )
    assert not assess_checkpoint_anchor_quorum(
        witnesses=[first, duplicate_key], **args
    )["valid"]
    duplicate_id = dict(second, witness_id=first["witness_id"])
    assert not assess_checkpoint_anchor_quorum(
        witnesses=[first, duplicate_id], **args
    )["valid"]


def test_conflicting_checkpoint_candidate_cannot_satisfy_quorum(tmp_path):
    authority, head, domain, first, second = _fixture(tmp_path)
    other_head = create_signed_tree_head(
        log_id="quorum-lab", leaves=[{"different": True}],
        issued_at="2026-12-25T00:02:00Z", authority_private_key=authority,
    )
    from imia.w27_5_trust_anchor import SQLiteTrustAnchor
    admin, service = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    anchor = SQLiteTrustAnchor(
        database=tmp_path / "fork.sqlite",
        authorization_public_key=admin.public_key(), receipt_private_key=service,
    )
    prepared = create_checkpoint_anchor_request(
        request_id="fork-genesis", expected_anchor_sequence=0,
        expected_anchor_checkpoint_sha256=None, previous_tree_head=None,
        new_tree_head=other_head, consistency_proof=None,
        authority_public_key=authority.public_key(), expected_log_id="quorum-lab",
        authorization_private_key=admin,
    )
    fork = dict(second, receipt_public_key=service.public_key(),
                anchor_receipts=[anchor.compare_and_swap(request=prepared["request"])])
    result = assess_checkpoint_anchor_quorum(
        witnesses=[first, fork], threshold=2, candidate_tree_head=head,
        authority_public_key=authority.public_key(), expected_log_id="quorum-lab",
        expected_anchor_domain_fingerprint=domain,
    )
    assert not result["valid"]
    assert result["valid_witness_count"] == 1
    assert result["threshold"] == 2
    assert "insufficient valid independent-key witness histories" in result["errors"][0]


def test_threshold_and_witness_inputs_are_validated(tmp_path):
    authority, head, domain, first, second = _fixture(tmp_path)
    args = dict(
        witnesses=[first, second], candidate_tree_head=head,
        authority_public_key=authority.public_key(), expected_log_id="quorum-lab",
        expected_anchor_domain_fingerprint=domain,
    )
    assert not assess_checkpoint_anchor_quorum(threshold=0, **args)["valid"]
    assert not assess_checkpoint_anchor_quorum(threshold=3, **args)["valid"]
