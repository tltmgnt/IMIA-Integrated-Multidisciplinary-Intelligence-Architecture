from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_12_witnessed_transparency_log import (
    _root,
    create_signed_tree_head,
    leaf_hash,
)
from imia.w27_13_merkle_consistency import generate_consistency_proof
from imia.w27_14_pinned_tree_head_extension import verify_pinned_tree_head_extension


def _root_hex(leaves):
    return _root([leaf_hash(item) for item in leaves]).hex()


def _heads():
    key = Ed25519PrivateKey.generate()
    leaves = [{"event": i, "digest": f"event-{i}"} for i in range(7)]
    old = create_signed_tree_head(
        log_id="registry-log", leaves=leaves[:3], issued_at="2026-12-25T10:00:00Z",
        authority_private_key=key,
    )
    new = create_signed_tree_head(
        log_id="registry-log", leaves=leaves, issued_at="2026-12-25T10:01:00Z",
        authority_private_key=key, previous_tree_head=old,
    )
    proof = generate_consistency_proof(leaves, 3)
    return key, leaves, old, new, proof


def test_accepts_signed_extension_from_exact_durable_pin():
    key, _, old, new, proof = _heads()
    result = verify_pinned_tree_head_extension(
        previous_tree_head=old, new_tree_head=new, consistency_proof=proof,
        authority_public_key=key.public_key(),
        pinned_tree_head_sha256=old["tree_head_sha256"],
        minimum_tree_size=3, expected_log_id="registry-log",
    )
    assert result["valid"]
    assert result["previous_tree_size"] == 3
    assert result["accepted_tree_size"] == 7
    assert result["pin_update_required"] is True


def test_rejects_wrong_pin_log_authority_and_invalid_signature():
    key, _, old, new, proof = _heads()
    args = dict(
        previous_tree_head=old, new_tree_head=new, consistency_proof=proof,
        authority_public_key=key.public_key(),
        pinned_tree_head_sha256=old["tree_head_sha256"],
        minimum_tree_size=3, expected_log_id="registry-log",
    )
    assert not verify_pinned_tree_head_extension(
        **{**args, "pinned_tree_head_sha256": "0" * 64}
    )["valid"]
    assert not verify_pinned_tree_head_extension(
        **{**args, "expected_log_id": "other-log"}
    )["valid"]
    assert not verify_pinned_tree_head_extension(
        **{**args, "authority_public_key": Ed25519PrivateKey.generate().public_key()}
    )["valid"]
    tampered = dict(new, root_sha256="f" * 64)
    assert not verify_pinned_tree_head_extension(
        **{**args, "new_tree_head": tampered}
    )["valid"]


def test_rejects_corrupt_consistency_proof_and_rollback_floor():
    key, _, old, new, proof = _heads()
    args = dict(
        previous_tree_head=old, new_tree_head=new,
        authority_public_key=key.public_key(),
        pinned_tree_head_sha256=old["tree_head_sha256"],
        minimum_tree_size=3, expected_log_id="registry-log",
    )
    bad_proof = list(proof)
    bad_proof[0] = "f" * 64
    assert not verify_pinned_tree_head_extension(
        **args, consistency_proof=bad_proof
    )["valid"]
    assert not verify_pinned_tree_head_extension(
        **{**args, "minimum_tree_size": 8}, consistency_proof=proof
    )["valid"]


def test_rejects_new_head_not_directly_linked_to_pinned_head():
    key, leaves, old, _, proof = _heads()
    forked = create_signed_tree_head(
        log_id="registry-log", leaves=leaves,
        issued_at="2026-12-25T10:02:00Z", authority_private_key=key,
    )
    result = verify_pinned_tree_head_extension(
        previous_tree_head=old, new_tree_head=forked,
        consistency_proof=proof, authority_public_key=key.public_key(),
        pinned_tree_head_sha256=old["tree_head_sha256"],
        minimum_tree_size=3, expected_log_id="registry-log",
    )
    assert not result["valid"]
