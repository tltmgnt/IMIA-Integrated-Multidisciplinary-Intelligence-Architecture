from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from imia.w27_12_witnessed_transparency_log import verify_signed_tree_head
from imia.w27_13_merkle_consistency import verify_consistency_proof


def verify_pinned_tree_head_extension(
    *,
    previous_tree_head: Mapping[str, Any],
    new_tree_head: Mapping[str, Any],
    consistency_proof: Sequence[str],
    authority_public_key: Ed25519PublicKey,
    pinned_tree_head_sha256: str,
    minimum_tree_size: int,
    expected_log_id: str,
) -> dict[str, Any]:
    """Verify signed old/new heads and a consistency proof from a pinned head.

    This is a non-mutating verifier. Callers must durably store the accepted
    new head digest/size after their own policy and transaction checks.
    """
    errors: list[str] = []
    if not isinstance(previous_tree_head, Mapping) or not isinstance(new_tree_head, Mapping):
        return {"valid": False, "errors": ["tree heads must be objects"]}
    if previous_tree_head.get("log_id") != expected_log_id or new_tree_head.get("log_id") != expected_log_id:
        return {"valid": False, "errors": ["tree head log_id does not match expected log"]}
    previous_digest = previous_tree_head.get("tree_head_sha256")
    if previous_digest != pinned_tree_head_sha256:
        return {"valid": False, "errors": ["previous tree head does not match durable pin"]}

    previous_check = verify_signed_tree_head(
        tree_head=previous_tree_head,
        authority_public_key=authority_public_key,
    )
    if not previous_check.get("valid"):
        errors.extend(f"previous head: {item}" for item in previous_check.get("errors", []))
    new_check = verify_signed_tree_head(
        tree_head=new_tree_head,
        authority_public_key=authority_public_key,
        pinned_previous_tree_head_sha256=pinned_tree_head_sha256,
        minimum_tree_size=minimum_tree_size,
    )
    if not new_check.get("valid"):
        errors.extend(f"new head: {item}" for item in new_check.get("errors", []))
    if errors:
        return {"valid": False, "errors": errors}

    old_size = previous_check["tree_size"]
    new_size = new_check["tree_size"]
    if new_size <= old_size:
        return {"valid": False, "errors": ["new tree size must strictly exceed pinned tree size"]}
    consistent = verify_consistency_proof(
        old_tree_size=old_size,
        new_tree_size=new_size,
        old_root=previous_check["root_sha256"],
        new_root=new_check["root_sha256"],
        proof=consistency_proof,
    )
    if not consistent:
        return {"valid": False, "errors": ["Merkle consistency proof is invalid"]}
    return {
        "valid": True,
        "log_id": expected_log_id,
        "previous_tree_head_sha256": pinned_tree_head_sha256,
        "accepted_tree_head_sha256": new_check["tree_head_sha256"],
        "previous_tree_size": old_size,
        "accepted_tree_size": new_size,
        "errors": [],
        "pin_update_required": True,
    }
