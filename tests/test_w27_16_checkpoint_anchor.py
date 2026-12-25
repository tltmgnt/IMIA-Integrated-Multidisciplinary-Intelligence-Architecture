from __future__ import annotations

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_5_trust_anchor import SQLiteTrustAnchor
from imia.w27_12_witnessed_transparency_log import create_signed_tree_head
from imia.w27_13_merkle_consistency import generate_consistency_proof
from imia.w27_16_checkpoint_anchor import (
    CheckpointAnchorError, create_checkpoint_anchor_request,
    verify_checkpoint_anchor_receipt,
)


def head(key, leaves, previous=None, issued_at="2026-12-25T00:00:00Z"):
    return create_signed_tree_head(
        log_id="lab-log", leaves=leaves, issued_at=issued_at,
        authority_private_key=key, previous_tree_head=previous,
    )


def make_anchor(tmp_path, admin, service):
    return SQLiteTrustAnchor(
        database=tmp_path / "independent-anchor.sqlite",
        authorization_public_key=admin.public_key(),
        receipt_private_key=service,
    )


def test_genesis_and_extension_are_bound_to_independent_anchor(tmp_path):
    authority, admin, service = (Ed25519PrivateKey.generate() for _ in range(3))
    anchor = make_anchor(tmp_path, admin, service)
    leaves = [{"measurement": i} for i in range(9)]

    initial = head(authority, leaves[:3])
    prepared0 = create_checkpoint_anchor_request(
        request_id="checkpoint-0", expected_anchor_sequence=0,
        expected_anchor_checkpoint_sha256=None, previous_tree_head=None,
        new_tree_head=initial, consistency_proof=None,
        authority_public_key=authority.public_key(), expected_log_id="lab-log",
        authorization_private_key=admin,
    )
    receipt0 = anchor.compare_and_swap(request=prepared0["request"])
    verified0 = verify_checkpoint_anchor_receipt(
        receipt=receipt0, receipt_public_key=service.public_key(),
        prepared_update=prepared0,
    )
    assert verified0["valid"]
    assert verified0["anchor_sequence"] == 1

    extended = head(
        authority, leaves, previous=initial,
        issued_at="2026-12-25T00:01:00Z",
    )
    prepared1 = create_checkpoint_anchor_request(
        request_id="checkpoint-1", expected_anchor_sequence=1,
        expected_anchor_checkpoint_sha256=prepared0["next_anchor_checkpoint_sha256"],
        previous_tree_head=initial, new_tree_head=extended,
        consistency_proof=generate_consistency_proof(leaves, 3),
        authority_public_key=authority.public_key(), expected_log_id="lab-log",
        authorization_private_key=admin, minimum_tree_size=3,
    )
    receipt1 = anchor.compare_and_swap(request=prepared1["request"])
    verified1 = verify_checkpoint_anchor_receipt(
        receipt=receipt1, receipt_public_key=service.public_key(),
        prepared_update=prepared1,
    )
    assert verified1["valid"]
    assert verified1["anchor_sequence"] == 2
    assert verified1["merkle_tree_size"] == 9
    assert anchor.verify_history(
        root_fingerprint=prepared1["anchor_domain_fingerprint"],
    )["valid"]


def test_checkpoint_receipt_tampering_and_wrong_prepared_update_rejected(tmp_path):
    authority, admin, service = (Ed25519PrivateKey.generate() for _ in range(3))
    anchor = make_anchor(tmp_path, admin, service)
    initial = head(authority, [{"x": 1}, {"x": 2}])
    prepared = create_checkpoint_anchor_request(
        request_id="checkpoint", expected_anchor_sequence=0,
        expected_anchor_checkpoint_sha256=None, previous_tree_head=None,
        new_tree_head=initial, consistency_proof=None,
        authority_public_key=authority.public_key(), expected_log_id="lab-log",
        authorization_private_key=admin,
    )
    receipt = anchor.compare_and_swap(request=prepared["request"])
    altered = dict(receipt, next_snapshot_sha256="f" * 64)
    assert not verify_checkpoint_anchor_receipt(
        receipt=altered, receipt_public_key=service.public_key(),
        prepared_update=prepared,
    )["valid"]
    other = dict(prepared)
    other["next_anchor_checkpoint_sha256"] = "f" * 64
    assert not verify_checkpoint_anchor_receipt(
        receipt=receipt, receipt_public_key=service.public_key(),
        prepared_update=other,
    )["valid"]


def test_wrong_log_and_stale_checkpoint_anchor_pin_rejected():
    authority, admin = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    signed = head(authority, [{"x": 1}])
    with pytest.raises(CheckpointAnchorError, match="log_id"):
        create_checkpoint_anchor_request(
            request_id="wrong-log", expected_anchor_sequence=0,
            expected_anchor_checkpoint_sha256=None, previous_tree_head=None,
            new_tree_head=signed, consistency_proof=None,
            authority_public_key=authority.public_key(), expected_log_id="other-log",
            authorization_private_key=admin,
        )
    with pytest.raises(CheckpointAnchorError, match="independently pinned anchor"):
        create_checkpoint_anchor_request(
            request_id="stale", expected_anchor_sequence=1,
            expected_anchor_checkpoint_sha256="f" * 64,
            previous_tree_head=signed, new_tree_head=signed,
            consistency_proof=[], authority_public_key=authority.public_key(),
            expected_log_id="lab-log", authorization_private_key=admin,
        )
