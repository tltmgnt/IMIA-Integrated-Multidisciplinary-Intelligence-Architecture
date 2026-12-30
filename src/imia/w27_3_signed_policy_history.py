"""Root-signed, hash-chained W27.2 trust-policy snapshots.

A valid snapshot proves that a configured Ed25519 trust root signed the policy
bytes. Trust-root provisioning, root-owner identity, trusted time, and durable
anti-rollback state remain external responsibilities.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re

from cryptography.exceptions import InvalidSignature
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from imia.w27_2_key_trust_policy import TRUST_POLICY_SCHEMA

SIGNED_POLICY_SCHEMA = "imia.w27-3-signed-reproduction-key-policy.v1"
_HEX = re.compile(r"^[0-9a-f]{64}$")


class SignedPolicyError(ValueError):
    """Malformed, unauthenticated, expired, or discontinuous policy history."""


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise SignedPolicyError(f"value is not canonical JSON: {exc}") from exc


def _instant(value: Any, label: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise SignedPolicyError(f"{label} must be an ISO-8601 timestamp")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SignedPolicyError(f"{label} is not a valid ISO-8601 timestamp") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise SignedPolicyError(f"{label} must include a timezone")
    return result


def _digest(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _HEX.fullmatch(value):
        raise SignedPolicyError(f"{label} must be a lowercase SHA-256 digest")
    return value


def _payload(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    payload = {k: v for k, v in snapshot.items()
               if k not in {"signature_base64", "snapshot_sha256"}}
    if payload.get("schema") != SIGNED_POLICY_SCHEMA:
        raise SignedPolicyError("unsupported signed policy snapshot schema")
    policy = payload.get("policy")
    if not isinstance(policy, Mapping) or policy.get("schema") != TRUST_POLICY_SCHEMA:
        raise SignedPolicyError("snapshot must contain a W27.2 trust policy")
    if not isinstance(policy.get("policy_id"), str) or not policy["policy_id"].strip():
        raise SignedPolicyError("policy_id must be non-empty")
    sequence = payload.get("sequence")
    if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
        raise SignedPolicyError("sequence must be a positive integer")
    issued = _instant(payload.get("issued_at"), "issued_at")
    expires = _instant(payload.get("expires_at"), "expires_at")
    if issued >= expires:
        raise SignedPolicyError("snapshot validity interval must be increasing")
    previous = payload.get("previous_snapshot_sha256")
    if sequence == 1:
        if previous is not None:
            raise SignedPolicyError("initial snapshot must not have a predecessor")
    else:
        _digest(previous, "previous_snapshot_sha256")
    return payload


def create_signed_policy_snapshot(
    *, policy: Mapping[str, Any], sequence: int, issued_at: str, expires_at: str,
    root_private_key: Any, previous_snapshot_sha256: str | None = None,
) -> dict[str, Any]:
    """Create a root-signed policy snapshot; sequence 1 starts a new history."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    except ImportError as exc:
        raise SignedPolicyError("Ed25519 requires the optional cryptography dependency") from exc
    if not isinstance(root_private_key, Ed25519PrivateKey):
        raise SignedPolicyError("root_private_key must be an Ed25519 private key")
    if not isinstance(policy, Mapping):
        raise SignedPolicyError("policy must be a mapping")
    snapshot = {
        "schema": SIGNED_POLICY_SCHEMA,
        "sequence": sequence,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "previous_snapshot_sha256": previous_snapshot_sha256,
        "policy": dict(policy),
    }
    payload = _payload(snapshot)
    signature = root_private_key.sign(_canonical(payload))
    snapshot["signature_base64"] = base64.b64encode(signature).decode("ascii")
    snapshot["snapshot_sha256"] = hashlib.sha256(_canonical(snapshot)).hexdigest()
    return snapshot


def verify_signed_policy_snapshot(
    *, snapshot: Mapping[str, Any], trusted_root_public_key: Any,
    verification_time: str, expected_previous_snapshot_sha256: str | None = None,
    minimum_sequence: int = 1,
) -> dict[str, Any]:
    """Verify root signature, digest, validity and caller-pinned anti-rollback head."""
    errors: list[str] = []
    signature_valid = False
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        if not isinstance(snapshot, Mapping):
            raise SignedPolicyError("snapshot must be a mapping")
        if not isinstance(trusted_root_public_key, Ed25519PublicKey):
            raise SignedPolicyError("trusted_root_public_key must be Ed25519")
        payload = _payload(snapshot)
        now = _instant(verification_time, "verification_time")
        issued = _instant(payload["issued_at"], "issued_at")
        expires = _instant(payload["expires_at"], "expires_at")
        if now < issued:
            raise SignedPolicyError("snapshot is not yet valid")
        if now >= expires:
            raise SignedPolicyError("snapshot is expired")
        sequence = payload["sequence"]
        if isinstance(minimum_sequence, bool) or not isinstance(minimum_sequence, int) or minimum_sequence < 1:
            raise SignedPolicyError("minimum_sequence must be a positive integer")
        if sequence < minimum_sequence:
            raise SignedPolicyError("snapshot sequence is below minimum_sequence")
        if expected_previous_snapshot_sha256 is not None:
            _digest(expected_previous_snapshot_sha256, "expected_previous_snapshot_sha256")
        if payload["previous_snapshot_sha256"] != expected_previous_snapshot_sha256:
            raise SignedPolicyError("snapshot predecessor does not match pinned history head")
        claimed = _digest(snapshot.get("snapshot_sha256"), "snapshot_sha256")
        unsigned = {k: v for k, v in snapshot.items() if k != "snapshot_sha256"}
        actual = hashlib.sha256(_canonical(unsigned)).hexdigest()
        if claimed != actual:
            raise SignedPolicyError("snapshot digest mismatch")
        encoded = snapshot.get("signature_base64")
        if not isinstance(encoded, str):
            raise SignedPolicyError("signature_base64 is missing")
        try:
            signature = base64.b64decode(encoded, validate=True)
        except (ValueError, base64.binascii.Error) as exc:
            raise SignedPolicyError("signature is not valid base64") from exc
        if len(signature) != 64:
            raise SignedPolicyError("Ed25519 signature must be 64 bytes")
        trusted_root_public_key.verify(signature, _canonical(payload))
        signature_valid = True
    except (SignedPolicyError, InvalidSignature, ImportError) as exc:
        # Fail closed while preserving a compact, inspectable reason.
        errors.append(str(exc) or exc.__class__.__name__)
    return {
        "valid": signature_valid and not errors,
        "errors": errors,
        "sequence": snapshot.get("sequence") if isinstance(snapshot, Mapping) else None,
        "snapshot_sha256": snapshot.get("snapshot_sha256") if isinstance(snapshot, Mapping) else None,
        "root_signature_valid": signature_valid,
        "root_owner_identity_authenticated": False,
        "trusted_timestamp_established": False,
        "anti_rollback_state_persisted": False,
    }


def verify_signed_policy_history(
    *, snapshots: Sequence[Mapping[str, Any]], trusted_root_public_key: Any,
    verification_time: str, minimum_sequence: int = 1,
) -> dict[str, Any]:
    """Verify a complete oldest-to-newest chain and monotonic key revocations.

    The caller must retain the full history and pin its latest digest/sequence in
    durable state to prevent an attacker from presenting an older valid prefix.
    """
    errors: list[str] = []
    if not isinstance(snapshots, Sequence) or isinstance(snapshots, (str, bytes)) or not snapshots:
        return {"valid": False, "errors": ["snapshots must be a non-empty sequence"],
                "verified_snapshots": 0, "anti_rollback_state_persisted": False}
    previous_digest = None
    previous_policy = None
    previous_issued_at = None
    try:
        now = _instant(verification_time, "verification_time")
    except SignedPolicyError as exc:
        return {"valid": False, "errors": [str(exc)],
                "verified_snapshots": 0, "anti_rollback_state_persisted": False}
    expected_sequence = minimum_sequence
    for index, snapshot in enumerate(snapshots):
        if not isinstance(snapshot, Mapping) or snapshot.get("sequence") != expected_sequence:
            errors.append(f"snapshot[{index}]: sequence must be exactly {expected_sequence}")
            break
        try:
            issued_at = _instant(snapshot.get("issued_at"), f"snapshot[{index}].issued_at")
        except SignedPolicyError as exc:
            errors.append(f"snapshot[{index}]: {exc}")
            break
        if issued_at > now:
            errors.append(f"snapshot[{index}]: issued_at is in the future")
            break
        if previous_issued_at is not None and issued_at < previous_issued_at:
            errors.append(f"snapshot[{index}]: issued_at moved backwards")
            break
        # Historical snapshots are verified at their own signed issuance time.
        # Only the latest snapshot must still be active at the current verification time.
        snapshot_verification_time = (
            verification_time if index == len(snapshots) - 1
            else snapshot.get("issued_at")
        )
        result = verify_signed_policy_snapshot(
            snapshot=snapshot, trusted_root_public_key=trusted_root_public_key,
            verification_time=snapshot_verification_time,
            expected_previous_snapshot_sha256=previous_digest,
            minimum_sequence=expected_sequence,
        )
        if not result["valid"]:
            errors.extend(f"snapshot[{index}]: {item}" for item in result["errors"])
            break
        policy = snapshot["policy"]
        entries = policy.get("keys")
        if not isinstance(entries, list):
            errors.append(f"snapshot[{index}]: policy keys must be a list")
            break
        current = {entry["key_id"]: entry for entry in entries
                   if isinstance(entry, Mapping) and isinstance(entry.get("key_id"), str)}
        if len(current) != len(entries):
            errors.append(f"snapshot[{index}]: malformed or duplicate key entries")
            break
        if previous_policy is not None:
            for key_id, old in previous_policy.items():
                new = current.get(key_id)
                if new is None:
                    errors.append(f"snapshot[{index}]: key {key_id} was removed from history")
                    break
                if new.get("public_key_base64") != old.get("public_key_base64") or new.get("algorithm") != old.get("algorithm"):
                    errors.append(f"snapshot[{index}]: key material or algorithm changed for {key_id}")
                    break
                old_revoked = old.get("revoked_at")
                new_revoked = new.get("revoked_at")
                if old_revoked is not None and new_revoked is None:
                    errors.append(f"snapshot[{index}]: revocation was cleared for {key_id}")
                    break
                if (old_revoked is not None and new_revoked is not None
                        and _instant(new_revoked, "revoked_at") > _instant(old_revoked, "revoked_at")):
                        errors.append(f"snapshot[{index}]: revocation was moved later for {key_id}")
                        break
            if errors:
                break
        previous_policy = current
        previous_issued_at = issued_at
        previous_digest = result["snapshot_sha256"]
        expected_sequence = snapshot["sequence"] + 1
    return {
        "valid": not errors,
        "errors": errors,
        "verified_snapshots": len(snapshots) if not errors else index,
        "latest_sequence": expected_sequence - 1 if not errors else None,
        "latest_snapshot_sha256": previous_digest if not errors else None,
        "root_signatures_valid": not errors,
        "revocations_monotonic": not errors,
        "anti_rollback_state_persisted": False,
        "root_owner_identity_authenticated": False,
        "trusted_timestamp_established": False,
    }
