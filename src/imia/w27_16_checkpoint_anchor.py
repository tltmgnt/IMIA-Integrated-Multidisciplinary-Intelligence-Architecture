"""W27.16 bridge from witnessed Merkle checkpoints to an independent anchor.

The adapter binds a log/authority-specific checkpoint state digest to W27.5's
signed append-only compare-and-swap protocol. The anchor's sequence is an
independent receipt sequence; it is intentionally distinct from Merkle size,
which may grow by more than one leaf per publication.
"""
from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from imia.w27_5_trust_anchor import (
    TrustAnchorError,
    _canonical,
    _fp,
    create_anchor_update_request,
    verify_anchor_receipt,
)
from imia.w27_12_witnessed_transparency_log import verify_signed_tree_head
from imia.w27_14_pinned_tree_head_extension import verify_pinned_tree_head_extension

CHECKPOINT_SCHEMA = "imia.w27-16-checkpoint-anchor-state.v1"


class CheckpointAnchorError(ValueError):
    """Checkpoint cannot be safely bound to or acknowledged by the anchor."""


def _public_key_fingerprint(public_key: Ed25519PublicKey) -> str:
    if not isinstance(public_key, Ed25519PublicKey):
        raise CheckpointAnchorError("authority_public_key must be Ed25519")
    raw = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return hashlib.sha256(raw).hexdigest()


def checkpoint_anchor_domain(
    *, log_id: str, authority_public_key: Ed25519PublicKey,
) -> str:
    """Derive an anchor namespace bound to one log and one pinned authority."""
    if not isinstance(log_id, str) or not log_id.strip():
        raise CheckpointAnchorError("log_id must be non-empty")
    payload = {
        "schema": CHECKPOINT_SCHEMA,
        "log_id": log_id,
        "authority_key_fingerprint": _public_key_fingerprint(authority_public_key),
    }
    return hashlib.sha256(_canonical(payload)).hexdigest()


def checkpoint_state_digest(
    *, tree_head: Mapping[str, Any], expected_log_id: str,
    authority_public_key: Ed25519PublicKey,
) -> dict[str, Any]:
    """Verify a signed tree head and hash its complete checkpoint identity."""
    if not isinstance(tree_head, Mapping) or tree_head.get("log_id") != expected_log_id:
        raise CheckpointAnchorError("tree-head log_id does not match expected log")
    verified = verify_signed_tree_head(
        tree_head=tree_head, authority_public_key=authority_public_key,
    )
    if not verified.get("valid"):
        raise CheckpointAnchorError(
            "signed tree-head verification failed: "
            + "; ".join(verified.get("errors", []))
        )
    authority_fp = _public_key_fingerprint(authority_public_key)
    state = {
        "schema": CHECKPOINT_SCHEMA,
        "log_id": expected_log_id,
        "authority_key_fingerprint": authority_fp,
        "tree_head_sha256": verified["tree_head_sha256"],
        "tree_size": verified["tree_size"],
        "root_sha256": verified["root_sha256"],
    }
    return {
        **state,
        "checkpoint_state_sha256": hashlib.sha256(_canonical(state)).hexdigest(),
    }


def create_checkpoint_anchor_request(
    *, request_id: str, expected_anchor_sequence: int,
    expected_anchor_checkpoint_sha256: str | None,
    previous_tree_head: Mapping[str, Any] | None,
    new_tree_head: Mapping[str, Any],
    consistency_proof: Sequence[str] | None,
    authority_public_key: Ed25519PublicKey,
    expected_log_id: str,
    authorization_private_key: Any,
    minimum_tree_size: int = 1,
) -> dict[str, Any]:
    """Verify a checkpoint and prepare a W27.5 signed exact-next CAS request.

    Genesis requires an out-of-band authenticated initial tree head. For later
    updates, W27.14 verifies both signed heads, predecessor linkage, pinned
    prior digest and Merkle consistency. Anchor sequence counts receipts, not
    leaves, so tree sizes may advance by arbitrary positive increments.
    """
    if (
        isinstance(expected_anchor_sequence, bool)
        or not isinstance(expected_anchor_sequence, int)
        or expected_anchor_sequence < 0
    ):
        raise CheckpointAnchorError("expected_anchor_sequence must be non-negative")
    if (expected_anchor_sequence == 0) != (expected_anchor_checkpoint_sha256 is None):
        raise CheckpointAnchorError("anchor sequence/checkpoint digest pair is inconsistent")

    new_state = checkpoint_state_digest(
        tree_head=new_tree_head, expected_log_id=expected_log_id,
        authority_public_key=authority_public_key,
    )
    domain = checkpoint_anchor_domain(
        log_id=expected_log_id, authority_public_key=authority_public_key,
    )

    if previous_tree_head is None:
        if expected_anchor_sequence != 0:
            raise CheckpointAnchorError("non-genesis anchor update requires previous_tree_head")
        if consistency_proof not in (None, []):
            raise CheckpointAnchorError("genesis checkpoint must not include a consistency proof")
        expected_digest = None
    else:
        if expected_anchor_sequence == 0:
            raise CheckpointAnchorError("genesis anchor cannot have a previous tree head")
        previous_state = checkpoint_state_digest(
            tree_head=previous_tree_head, expected_log_id=expected_log_id,
            authority_public_key=authority_public_key,
        )
        expected_digest = previous_state["checkpoint_state_sha256"]
        if expected_anchor_checkpoint_sha256 != expected_digest:
            raise CheckpointAnchorError("previous checkpoint does not match independently pinned anchor")
        verified = verify_pinned_tree_head_extension(
            previous_tree_head=previous_tree_head,
            new_tree_head=new_tree_head,
            consistency_proof=consistency_proof or [],
            authority_public_key=authority_public_key,
            pinned_tree_head_sha256=previous_state["tree_head_sha256"],
            minimum_tree_size=minimum_tree_size,
            expected_log_id=expected_log_id,
        )
        if not verified.get("valid"):
            raise CheckpointAnchorError(
                "Merkle checkpoint extension verification failed: "
                + "; ".join(verified.get("errors", []))
            )

    request = create_anchor_update_request(
        request_id=request_id,
        root_fingerprint=domain,
        expected_sequence=expected_anchor_sequence,
        expected_snapshot_sha256=expected_digest,
        next_sequence=expected_anchor_sequence + 1,
        next_snapshot_sha256=new_state["checkpoint_state_sha256"],
        authorization_private_key=authorization_private_key,
    )
    return {
        "request": request,
        "anchor_domain_fingerprint": domain,
        "checkpoint": new_state,
        "expected_anchor_sequence": expected_anchor_sequence,
        "expected_anchor_checkpoint_sha256": expected_digest,
        "next_anchor_sequence": expected_anchor_sequence + 1,
        "next_anchor_checkpoint_sha256": new_state["checkpoint_state_sha256"],
        "merkle_tree_size": new_state["tree_size"],
        "merkle_tree_head_sha256": new_state["tree_head_sha256"],
    }


def verify_checkpoint_anchor_receipt(
    *, receipt: Mapping[str, Any], receipt_public_key: Any,
    prepared_update: Mapping[str, Any],
) -> dict[str, Any]:
    """Verify a W27.5 receipt and bind every checkpoint/CAS field to the request."""
    errors: list[str] = []
    request = prepared_update.get("request") if isinstance(prepared_update, Mapping) else None
    if not isinstance(request, Mapping):
        return {"valid": False, "errors": ["prepared update request is missing"]}
    checked = verify_anchor_receipt(receipt=receipt, receipt_public_key=receipt_public_key)
    if not checked.get("valid"):
        errors.extend(checked.get("errors", []))
    try:
        expected = {
            "request_id": request["request_id"],
            "request_payload_sha256": hashlib.sha256(_canonical(dict(request))).hexdigest(),
            "root_fingerprint": prepared_update["anchor_domain_fingerprint"],
            "expected_sequence": prepared_update["expected_anchor_sequence"],
            "expected_snapshot_sha256": prepared_update["expected_anchor_checkpoint_sha256"],
            "next_sequence": prepared_update["next_anchor_sequence"],
            "next_snapshot_sha256": prepared_update["next_anchor_checkpoint_sha256"],
        }
        for field, value in expected.items():
            if receipt.get(field) != value:
                errors.append(f"anchor receipt {field} does not match prepared checkpoint update")
    except (KeyError, TypeError, TrustAnchorError) as exc:
        errors.append(f"prepared checkpoint update is malformed: {exc}")
    return {
        "valid": not errors,
        "errors": errors,
        "checkpoint_state_sha256": prepared_update.get("next_anchor_checkpoint_sha256"),
        "merkle_tree_size": prepared_update.get("merkle_tree_size"),
        "anchor_sequence": prepared_update.get("next_anchor_sequence"),
        "signature_verification_passed": checked.get("valid", False),
        "trusted_timestamp_established": False,
        "anchor_administration_independence_established": False,
    }
