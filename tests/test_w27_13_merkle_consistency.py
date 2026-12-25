from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_12_witnessed_transparency_log import _root, leaf_hash
from imia.w27_13_merkle_consistency import (
    MerkleConsistencyError,
    generate_consistency_proof,
    verify_consistency_proof,
)


def _root_for(leaves):
    return _root([leaf_hash(item) for item in leaves]).hex()


def test_consistency_proofs_cover_all_old_new_size_pairs():
    for new_size in range(1, 40):
        leaves = [{"sequence": i, "payload": f"event-{i}"} for i in range(new_size)]
        for old_size in range(1, new_size + 1):
            proof = generate_consistency_proof(leaves, old_size)
            assert verify_consistency_proof(
                old_tree_size=old_size,
                new_tree_size=new_size,
                old_root=_root_for(leaves[:old_size]),
                new_root=_root_for(leaves),
                proof=proof,
            )


def test_consistency_proof_rejects_changed_prefix_and_corrupt_path():
    leaves = [{"event": i} for i in range(9)]
    proof = generate_consistency_proof(leaves, 4)
    changed_prefix = list(leaves)
    changed_prefix[1] = {"event": "substituted"}
    assert not verify_consistency_proof(
        old_tree_size=4, new_tree_size=9,
        old_root=_root_for(changed_prefix[:4]), new_root=_root_for(leaves),
        proof=proof,
    )
    corrupted = list(proof)
    corrupted[0] = "f" * 64
    assert not verify_consistency_proof(
        old_tree_size=4, new_tree_size=9,
        old_root=_root_for(leaves[:4]), new_root=_root_for(leaves),
        proof=corrupted,
    )


def test_consistency_proof_rejects_size_rollback_and_malformed_inputs():
    leaves = [{"event": i} for i in range(5)]
    root = _root_for(leaves)
    assert not verify_consistency_proof(
        old_tree_size=5, new_tree_size=4, old_root=root, new_root=root, proof=[]
    )
    assert not verify_consistency_proof(
        old_tree_size=0, new_tree_size=5, old_root=root, new_root=root, proof=[]
    )
    assert not verify_consistency_proof(
        old_tree_size=2, new_tree_size=5, old_root=root, new_root=root, proof=["bad"]
    )
    try:
        generate_consistency_proof(leaves, 0)
    except MerkleConsistencyError:
        pass
    else:
        raise AssertionError("zero-sized old tree must be rejected")


def test_equal_size_requires_identical_root_and_empty_proof():
    leaves = [{"event": 1}, {"event": 2}]
    root = _root_for(leaves)
    assert verify_consistency_proof(
        old_tree_size=2, new_tree_size=2, old_root=root, new_root=root, proof=[]
    )
    assert not verify_consistency_proof(
        old_tree_size=2, new_tree_size=2, old_root=root, new_root="f" * 64, proof=[]
    )
    assert not verify_consistency_proof(
        old_tree_size=2, new_tree_size=2, old_root=root, new_root=root, proof=["0" * 64]
    )
