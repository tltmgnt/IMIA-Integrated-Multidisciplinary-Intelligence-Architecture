"""Root-signed approval-receipt policy snapshots.

A valid signature authenticates policy bytes relative to a configured Ed25519
root. Root identity, trusted time, and the independently retained anti-rollback
pin remain caller responsibilities.
"""
from __future__ import annotations

import base64
import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

APPROVAL_POLICY_SCHEMA = "imia.approval-receipt-policy.v1"


class ApprovalPolicyError(ValueError):
    """Malformed, unauthenticated, expired, or stale approval policy."""


@dataclass(frozen=True)
class VerifiedApprovalPolicy:
    policy_id: str
    sequence: int
    snapshot_sha256: str
    active_receipt_key_id: str
    allowed_receipt_key_ids: frozenset[str]
    revoked_receipt_key_ids: frozenset[str]
    issued_at: str
    expires_at: str


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ApprovalPolicyError(f"policy is not canonical JSON: {exc}") from exc


def _instant(value: Any, label: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise ApprovalPolicyError(f"{label} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ApprovalPolicyError(f"{label} is invalid") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ApprovalPolicyError(f"{label} must include a timezone")
    return parsed


def _payload(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    payload = {
        key: value for key, value in snapshot.items()
        if key not in {"signature_base64", "snapshot_sha256"}
    }
    if payload.get("schema") != APPROVAL_POLICY_SCHEMA:
        raise ApprovalPolicyError("unsupported approval policy schema")
    policy_id = payload.get("policy_id")
    if not isinstance(policy_id, str) or not policy_id.strip():
        raise ApprovalPolicyError("policy_id must be non-empty")
    sequence = payload.get("sequence")
    if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
        raise ApprovalPolicyError("sequence must be a positive integer")
    issued = _instant(payload.get("issued_at"), "issued_at")
    expires = _instant(payload.get("expires_at"), "expires_at")
    if issued >= expires:
        raise ApprovalPolicyError("policy validity interval must be increasing")
    active = payload.get("active_receipt_key_id")
    allowed = payload.get("allowed_receipt_key_ids")
    revoked = payload.get("revoked_receipt_key_ids")
    if not isinstance(active, str) or not active.strip():
        raise ApprovalPolicyError("active_receipt_key_id must be non-empty")
    for label, values in (
        ("allowed_receipt_key_ids", allowed),
        ("revoked_receipt_key_ids", revoked),
    ):
        if (not isinstance(values, list) or
                any(not isinstance(item, str) or not item.strip() for item in values) or
                len(values) != len(set(values))):
            raise ApprovalPolicyError(f"{label} must be a unique list of non-empty IDs")
    if active not in allowed:
        raise ApprovalPolicyError("active receipt key must be in the allowlist")
    if set(allowed) & set(revoked):
        raise ApprovalPolicyError("a receipt key cannot be both allowed and revoked")
    previous = payload.get("previous_snapshot_sha256")
    if sequence == 1:
        if previous is not None:
            raise ApprovalPolicyError("genesis policy must not have a predecessor")
    elif (not isinstance(previous, str) or len(previous) != 64 or
          any(ch not in "0123456789abcdef" for ch in previous)):
        raise ApprovalPolicyError("non-genesis policy requires a lowercase predecessor digest")
    return payload


def create_signed_approval_policy_snapshot(
    *, policy_id: str, sequence: int, issued_at: str, expires_at: str,
    active_receipt_key_id: str, allowed_receipt_key_ids: list[str],
    revoked_receipt_key_ids: list[str], root_private_key: Any,
    previous_snapshot_sha256: str | None = None,
) -> dict[str, Any]:
    """Create an Ed25519-signed policy snapshot; keep private key outside IMIA."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    except ImportError as exc:
        raise ApprovalPolicyError("Ed25519 requires the optional cryptography dependency") from exc
    if not isinstance(root_private_key, Ed25519PrivateKey):
        raise ApprovalPolicyError("root_private_key must be Ed25519")
    snapshot = {
        "schema": APPROVAL_POLICY_SCHEMA,
        "policy_id": policy_id,
        "sequence": sequence,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "previous_snapshot_sha256": previous_snapshot_sha256,
        "active_receipt_key_id": active_receipt_key_id,
        "allowed_receipt_key_ids": list(allowed_receipt_key_ids),
        "revoked_receipt_key_ids": list(revoked_receipt_key_ids),
    }
    payload = _payload(snapshot)
    snapshot["signature_base64"] = base64.b64encode(
        root_private_key.sign(_canonical(payload))
    ).decode("ascii")
    snapshot["snapshot_sha256"] = hashlib.sha256(_canonical(snapshot)).hexdigest()
    return snapshot


def verify_signed_approval_policy_snapshot(
    *, snapshot: Mapping[str, Any], trusted_root_public_key: Any,
    verification_time: str, minimum_sequence: int,
    expected_previous_snapshot_sha256: str | None,
) -> VerifiedApprovalPolicy:
    """Verify signature, validity and caller-pinned monotonic policy successor."""
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError as exc:
        raise ApprovalPolicyError("Ed25519 requires the optional cryptography dependency") from exc
    if not isinstance(snapshot, Mapping):
        raise ApprovalPolicyError("snapshot must be a mapping")
    if not isinstance(trusted_root_public_key, Ed25519PublicKey):
        raise ApprovalPolicyError("trusted_root_public_key must be Ed25519")
    if (isinstance(minimum_sequence, bool) or not isinstance(minimum_sequence, int)
            or minimum_sequence < 1):
        raise ApprovalPolicyError("minimum_sequence must be positive")
    if expected_previous_snapshot_sha256 is not None and (
        not isinstance(expected_previous_snapshot_sha256, str)
        or len(expected_previous_snapshot_sha256) != 64
        or any(ch not in "0123456789abcdef" for ch in expected_previous_snapshot_sha256)
    ):
        raise ApprovalPolicyError("expected predecessor must be a lowercase SHA-256 digest")
    payload = _payload(snapshot)
    now = _instant(verification_time, "verification_time")
    if now < _instant(payload["issued_at"], "issued_at"):
        raise ApprovalPolicyError("approval policy is not yet valid")
    if now >= _instant(payload["expires_at"], "expires_at"):
        raise ApprovalPolicyError("approval policy is expired")
    if payload["sequence"] != minimum_sequence:
        raise ApprovalPolicyError("approval policy sequence does not match required sequence")
    if payload["previous_snapshot_sha256"] != expected_previous_snapshot_sha256:
        raise ApprovalPolicyError("approval policy predecessor does not match external pin")
    claimed = snapshot.get("snapshot_sha256")
    if not isinstance(claimed, str) or len(claimed) != 64:
        raise ApprovalPolicyError("snapshot_sha256 is missing or malformed")
    unsigned = {key: value for key, value in snapshot.items() if key != "snapshot_sha256"}
    actual = hashlib.sha256(_canonical(unsigned)).hexdigest()
    if claimed != actual:
        raise ApprovalPolicyError("approval policy snapshot digest mismatch")
    encoded = snapshot.get("signature_base64")
    if not isinstance(encoded, str):
        raise ApprovalPolicyError("signature_base64 is missing")
    try:
        signature = base64.b64decode(encoded, validate=True)
        trusted_root_public_key.verify(signature, _canonical(payload))
    except (ValueError, InvalidSignature) as exc:
        raise ApprovalPolicyError("approval policy signature is invalid") from exc
    return VerifiedApprovalPolicy(
        policy_id=payload["policy_id"],
        sequence=payload["sequence"],
        snapshot_sha256=claimed,
        active_receipt_key_id=payload["active_receipt_key_id"],
        allowed_receipt_key_ids=frozenset(payload["allowed_receipt_key_ids"]),
        revoked_receipt_key_ids=frozenset(payload["revoked_receipt_key_ids"]),
        issued_at=payload["issued_at"],
        expires_at=payload["expires_at"],
    )
