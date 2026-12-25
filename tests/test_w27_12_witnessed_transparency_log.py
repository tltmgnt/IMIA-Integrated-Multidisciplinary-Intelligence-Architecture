from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_12_witnessed_transparency_log import (
    TransparencyLogError,
    create_signed_tree_head,
    detect_split_view,
    inclusion_proof,
    verify_inclusion_proof,
    verify_signed_tree_head,
)


def test_inclusion_proofs_cover_non_power_of_two_tree_sizes():
    for size in range(1, 12):
        leaves = [{"event": i, "digest": f"artifact-{i}"} for i in range(size)]
        head = create_signed_tree_head(
            log_id="test-log", leaves=leaves, issued_at="2026-12-25T12:00:00Z",
            authority_private_key=Ed25519PrivateKey.generate(),
        )
        for index, leaf in enumerate(leaves):
            proof = inclusion_proof(leaves, index)
            assert verify_inclusion_proof(
                leaf=leaf, index=index, tree_size=size, proof=proof,
                expected_root=head["root_sha256"],
            )
        altered = dict(leaves[0], digest="altered")
        assert not verify_inclusion_proof(
            leaf=altered, index=0, tree_size=size,
            proof=inclusion_proof(leaves, 0), expected_root=head["root_sha256"],
        )


def test_signed_tree_head_and_pinned_previous_head_continuity():
    key = Ed25519PrivateKey.generate()
    first_leaves = [{"checkpoint": 1}]
    first = create_signed_tree_head(
        log_id="witness-log", leaves=first_leaves, issued_at="t1",
        authority_private_key=key,
    )
    second = create_signed_tree_head(
        log_id="witness-log", leaves=first_leaves + [{"checkpoint": 2}],
        issued_at="t2", authority_private_key=key, previous_tree_head=first,
    )
    assert verify_signed_tree_head(
        tree_head=first, authority_public_key=key.public_key()
    )["valid"]
    assert verify_signed_tree_head(
        tree_head=second, authority_public_key=key.public_key(),
        pinned_previous_tree_head_sha256=first["tree_head_sha256"],
        minimum_tree_size=2,
    )["valid"]
    assert not verify_signed_tree_head(
        tree_head=second, authority_public_key=key.public_key(),
        pinned_previous_tree_head_sha256="0" * 64,
    )["valid"]


def test_tree_head_rejects_wrong_authority_tampering_and_rollback():
    key = Ed25519PrivateKey.generate()
    head = create_signed_tree_head(
        log_id="witness-log", leaves=[{"event": "a"}, {"event": "b"}],
        issued_at="t1", authority_private_key=key,
    )
    assert not verify_signed_tree_head(
        tree_head=head, authority_public_key=Ed25519PrivateKey.generate().public_key()
    )["valid"]
    changed = dict(head, root_sha256="f" * 64)
    assert not verify_signed_tree_head(
        tree_head=changed, authority_public_key=key.public_key()
    )["valid"]
    assert not verify_signed_tree_head(
        tree_head=head, authority_public_key=key.public_key(), minimum_tree_size=3
    )["valid"]


def test_split_view_detection_and_log_extension_rules():
    key = Ed25519PrivateKey.generate()
    original = create_signed_tree_head(
        log_id="witness-log", leaves=[{"event": "a"}], issued_at="t1",
        authority_private_key=key,
    )
    competing = create_signed_tree_head(
        log_id="witness-log", leaves=[{"event": "different"}], issued_at="t1",
        authority_private_key=key,
    )
    assert detect_split_view(original, competing)
    assert not detect_split_view(original, original)
    try:
        create_signed_tree_head(
            log_id="witness-log", leaves=[{"event": "a"}], issued_at="t2",
            authority_private_key=key, previous_tree_head=original,
        )
    except TransparencyLogError as exc:
        assert "strictly extend" in str(exc)
    else:
        raise AssertionError("non-growing log must be rejected")


def test_inclusion_verifier_rejects_invalid_index_and_corrupt_path():
    key = Ed25519PrivateKey.generate()
    leaves = [{"i": 0}, {"i": 1}, {"i": 2}]
    head = create_signed_tree_head(
        log_id="witness-log", leaves=leaves, issued_at="t1",
        authority_private_key=key,
    )
    proof = inclusion_proof(leaves, 1)
    assert not verify_inclusion_proof(
        leaf=leaves[1], index=3, tree_size=3, proof=proof,
        expected_root=head["root_sha256"],
    )
    assert not verify_inclusion_proof(
        leaf=leaves[1], index=1, tree_size=3, proof=["f" * 64],
        expected_root=head["root_sha256"],
    )
