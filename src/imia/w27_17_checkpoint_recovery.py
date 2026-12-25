"""W27.17 read-only recovery assessment from witnessed checkpoint receipts."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from imia.w27_5_trust_anchor import verify_anchor_receipt
from imia.w27_16_checkpoint_anchor import (
    CheckpointAnchorError,
    checkpoint_anchor_domain,
    checkpoint_state_digest,
)

RECOVERY_SCHEMA = "imia.w27-17-checkpoint-recovery-assessment.v1"


def assess_checkpoint_recovery(
    *,
    anchor_receipts: Sequence[Mapping[str, Any]],
    receipt_public_key: Ed25519PublicKey,
    expected_anchor_domain_fingerprint: str,
    candidate_tree_head: Mapping[str, Any],
    authority_public_key: Ed25519PublicKey,
    expected_log_id: str,
    local_pin: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Verify complete anchor history and assess local checkpoint recovery."""
    if not isinstance(receipt_public_key, Ed25519PublicKey):
        return _invalid("receipt_public_key must be Ed25519")
    if not isinstance(authority_public_key, Ed25519PublicKey):
        return _invalid("authority_public_key must be Ed25519")
    if not isinstance(expected_log_id, str) or not expected_log_id.strip():
        return _invalid("expected_log_id must be non-empty")
    if not isinstance(anchor_receipts, Sequence) or isinstance(anchor_receipts, (str, bytes)):
        return _invalid("anchor_receipts must be an ordered sequence")
    if not anchor_receipts:
        return _invalid("complete anchor receipt history is empty")

    try:
        expected_domain = checkpoint_anchor_domain(
            log_id=expected_log_id, authority_public_key=authority_public_key,
        )
    except CheckpointAnchorError as exc:
        return _invalid(str(exc))
    if expected_anchor_domain_fingerprint != expected_domain:
        return _invalid("anchor domain does not match expected log and authority")

    errors: list[str] = []
    previous_snapshot: str | None = None
    seen_request_ids: set[str] = set()
    for sequence, receipt in enumerate(anchor_receipts, start=1):
        if not isinstance(receipt, Mapping):
            errors.append(f"anchor receipt {sequence} is not a mapping")
            break
        checked = verify_anchor_receipt(
            receipt=receipt, receipt_public_key=receipt_public_key,
        )
        if not checked.get("valid"):
            errors.extend(
                f"anchor receipt {sequence}: {message}"
                for message in checked.get("errors", [])
            )
            break
        if receipt.get("root_fingerprint") != expected_domain:
            errors.append(f"anchor receipt {sequence} belongs to another anchor domain")
            break
        request_id = receipt.get("request_id")
        if (
            not isinstance(request_id, str) or not request_id.strip()
            or request_id in seen_request_ids
        ):
            errors.append(f"anchor receipt {sequence} has a missing or replayed request_id")
            break
        seen_request_ids.add(request_id)
        if receipt.get("expected_sequence") != sequence - 1:
            errors.append(f"anchor receipt {sequence} has a non-contiguous prior sequence")
            break
        if receipt.get("expected_snapshot_sha256") != previous_snapshot:
            errors.append(f"anchor receipt {sequence} does not extend the preceding checkpoint")
            break
        if receipt.get("next_sequence") != sequence:
            errors.append(f"anchor receipt {sequence} has an invalid next sequence")
            break
        next_snapshot = receipt.get("next_snapshot_sha256")
        if not isinstance(next_snapshot, str) or len(next_snapshot) != 64:
            errors.append(f"anchor receipt {sequence} has an invalid checkpoint digest")
            break
        previous_snapshot = next_snapshot

    if errors:
        return _invalid(*errors, anchor_receipt_count=len(anchor_receipts))

    try:
        candidate = checkpoint_state_digest(
            tree_head=candidate_tree_head,
            expected_log_id=expected_log_id,
            authority_public_key=authority_public_key,
        )
    except (CheckpointAnchorError, KeyError, TypeError, ValueError) as exc:
        return _invalid(
            f"candidate checkpoint verification failed: {exc}",
            anchor_receipt_count=len(anchor_receipts),
        )
    if candidate["checkpoint_state_sha256"] != previous_snapshot:
        return _invalid(
            "candidate checkpoint is not the latest independently anchored state",
            anchor_receipt_count=len(anchor_receipts),
            anchor_sequence=len(anchor_receipts),
            anchored_checkpoint_state_sha256=previous_snapshot,
            candidate_checkpoint_state_sha256=candidate["checkpoint_state_sha256"],
        )

    if local_pin is None:
        local_status = "MISSING"
        action = "REBUILD_LOCAL_PIN_AFTER_OPERATOR_REVIEW"
    elif not isinstance(local_pin, Mapping):
        return _invalid("local_pin must be a mapping or None",
                        anchor_receipt_count=len(anchor_receipts))
    else:
        local_authority = local_pin.get(
            "authority_fingerprint", local_pin.get("authority_key_fingerprint")
        )
        matches = (
            local_pin.get("log_id") == expected_log_id
            and local_authority == candidate["authority_key_fingerprint"]
            and local_pin.get("tree_head_sha256") == candidate["tree_head_sha256"]
            and local_pin.get("tree_size") == candidate["tree_size"]
            and local_pin.get("root_sha256") == candidate["root_sha256"]
        )
        local_status = "MATCHES_ANCHOR" if matches else "CONFLICTS_WITH_ANCHOR"
        action = "NO_ACTION" if matches else "QUARANTINE_LOCAL_STATE_AND_REVIEW"

    return {
        "schema": RECOVERY_SCHEMA,
        "valid": True,
        "errors": [],
        "anchor_history_verified": True,
        "anchor_receipt_count": len(anchor_receipts),
        "anchor_sequence": len(anchor_receipts),
        "anchor_domain_fingerprint": expected_domain,
        "anchored_checkpoint_state_sha256": previous_snapshot,
        "candidate_checkpoint": candidate,
        "local_pin_status": local_status,
        "recommended_operator_action": action,
        "local_storage_mutated": False,
        "trusted_timestamp_established": False,
        "anchor_administration_independence_established": False,
        "scientific_truth_established": False,
    }


def _invalid(
    *errors: str,
    anchor_receipt_count: int = 0,
    **details: Any,
) -> dict[str, Any]:
    return {
        "schema": RECOVERY_SCHEMA,
        "valid": False,
        "errors": list(errors),
        "anchor_history_verified": False,
        "anchor_receipt_count": anchor_receipt_count,
        "recommended_operator_action": "STOP_AND_INVESTIGATE",
        "local_storage_mutated": False,
        "trusted_timestamp_established": False,
        "anchor_administration_independence_established": False,
        "scientific_truth_established": False,
        **details,
    }
