from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from imia.w27_12_witnessed_transparency_log import (
    TransparencyLogError,
    _hex_digest,
    _node_hash,
    _root,
    leaf_hash,
)

class MerkleConsistencyError(ValueError):
    """Raised when a Merkle consistency-proof input is malformed."""


def _subproof(old_size: int, leaves: Sequence[bytes], complete: bool) -> list[bytes]:
    """RFC-6962 SUBPROOF recursion over already-hashed leaves."""
    new_size = len(leaves)
    if old_size == new_size:
        return [] if complete else [_root(leaves)]
    split = 1 << ((new_size - 1).bit_length() - 1)
    if old_size <= split:
        return _subproof(old_size, leaves[:split], complete) + [_root(leaves[split:])]
    return _subproof(old_size - split, leaves[split:], False) + [_root(leaves[:split])]


def generate_consistency_proof(leaves: Sequence[Any], old_tree_size: int) -> list[str]:
    """Generate a proof that the first old_tree_size leaves prefix the full tree."""
    if not isinstance(leaves, Sequence) or isinstance(leaves, (str, bytes)):
        raise MerkleConsistencyError("leaves must be a sequence")
    if (isinstance(old_tree_size, bool) or not isinstance(old_tree_size, int)
            or not 1 <= old_tree_size <= len(leaves)):
        raise MerkleConsistencyError("old_tree_size must be within the non-empty tree")
    hashes = [leaf_hash(item) for item in leaves]
    if old_tree_size == len(hashes):
        return []
    return [value.hex() for value in _subproof(old_tree_size, hashes, True)]


def verify_consistency_proof(
    *, old_tree_size: int, new_tree_size: int, old_root: str, new_root: str,
    proof: Sequence[str],
) -> bool:
    """Verify RFC-6962-style append-only consistency between two tree heads.

    The verifier receives only the two roots, sizes, and audit path; it does not
    need the original leaf contents. A valid proof establishes that the smaller
    tree is a prefix of the larger tree under the log's hash construction.
    """
    if (isinstance(old_tree_size, bool) or not isinstance(old_tree_size, int)
            or isinstance(new_tree_size, bool) or not isinstance(new_tree_size, int)
            or old_tree_size < 1 or new_tree_size < old_tree_size):
        return False
    if not isinstance(proof, Sequence) or isinstance(proof, (str, bytes)):
        return False
    try:
        first_root = _hex_digest(old_root, "old_root")
        second_root = _hex_digest(new_root, "new_root")
        path = [_hex_digest(item, "proof item") for item in proof]
        if old_tree_size == new_tree_size:
            return not path and first_root == second_root
        fn = old_tree_size - 1
        sn = new_tree_size - 1
        while fn & 1:
            fn >>= 1
            sn >>= 1
        if fn == 0:
            first = second = first_root
        else:
            if not path:
                return False
            first = second = path.pop(0)
        for sibling in path:
            if sn == 0:
                return False
            if (fn & 1) or fn == sn:
                first = _node_hash(sibling, first)
                second = _node_hash(sibling, second)
                while fn and not (fn & 1):
                    fn >>= 1
                    sn >>= 1
            else:
                second = _node_hash(second, sibling)
            fn >>= 1
            sn >>= 1
        return sn == 0 and first == first_root and second == second_root
    except (TransparencyLogError, TypeError, ValueError):
        return False
