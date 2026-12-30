"""Root-signed key-policy bridge for the Independent Discovery Network.

The bridge consumes the existing W27.3 signed policy history and resolves
independent-implementation verifier keys only when their signed policy grants
the required lane scope at the declared verification time.
"""
from __future__ import annotations

import base64
import binascii
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from .idvn_irrl_integration import assess_discovery_network_with_trusted_authorities
from .w27_3_signed_policy_history import verify_signed_policy_history

IDVN_IMPLEMENTATION_SCOPE = "independent_implementation"


def _instant(value: Any, label: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a timezone-aware ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{label} must be a valid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{label} must include a timezone")
    return parsed


def resolve_idvn_verifier_keys(
    *,
    evidence_records: Sequence[Mapping[str, Any]],
    signed_policy_snapshots: Sequence[Mapping[str, Any]],
    trusted_root_public_key: Any,
    verification_time: str,
    minimum_sequence: int = 1,
) -> dict[str, Any]:
    """Resolve IDVN verifier public keys from a root-signed, non-rollback policy.

    The full oldest-to-newest policy history is required. The caller remains
    responsible for pinning the latest sequence/digest in durable external state.
    """
    if isinstance(minimum_sequence, bool) or not isinstance(minimum_sequence, int) or minimum_sequence < 1:
        return {
            "valid": False, "status": "BLOCKED", "trusted_public_keys": {},
            "errors": ["minimum_sequence must be a positive integer"],
            "policy_history": {"valid": False, "errors": ["invalid minimum_sequence"]},
        }
    history = verify_signed_policy_history(
        snapshots=signed_policy_snapshots,
        trusted_root_public_key=trusted_root_public_key,
        verification_time=verification_time,
        minimum_sequence=1,
    )
    if history.get("valid") is True and history.get("latest_sequence", 0) < minimum_sequence:
        history = {
            **history, "valid": False,
            "errors": [f"latest policy sequence is below minimum_sequence {minimum_sequence}"],
        }
    if history.get("valid") is not True:
        return {
            "valid": False, "status": "BLOCKED", "trusted_public_keys": {},
            "errors": list(history.get("errors", ["signed policy history is invalid"])),
            "policy_history": history,
        }
    if not isinstance(evidence_records, Sequence) or isinstance(evidence_records, (str, bytes)):
        return {
            "valid": False, "status": "BLOCKED", "trusted_public_keys": {},
            "errors": ["evidence_records must be a sequence"],
            "policy_history": history,
        }
    now = _instant(verification_time, "verification_time")
    policy = signed_policy_snapshots[-1].get("policy")
    if not isinstance(policy, Mapping) or not isinstance(policy.get("keys"), list):
        return {
            "valid": False, "status": "BLOCKED", "trusted_public_keys": {},
            "errors": ["latest signed policy must contain a keys list"],
            "policy_history": history,
        }
    entries: dict[str, Mapping[str, Any]] = {}
    errors: list[str] = []
    for entry in policy["keys"]:
        if not isinstance(entry, Mapping):
            errors.append("signed policy key entry must be an object")
            continue
        key_id = entry.get("key_id")
        if not isinstance(key_id, str) or not key_id.strip():
            errors.append("signed policy key_id must be non-empty")
            continue
        if key_id in entries:
            errors.append(f"duplicate signed policy key_id: {key_id}")
            continue
        entries[key_id] = entry

    required_ids: set[str] = set()
    for record in evidence_records:
        if not isinstance(record, Mapping):
            errors.append("evidence record must be an object")
            continue
        if record.get("lane") != IDVN_IMPLEMENTATION_SCOPE:
            continue
        receipt = record.get("signed_receipt")
        if not isinstance(receipt, Mapping):
            errors.append(f"{record.get('evidence_id', '<unknown>')}: missing signed_receipt")
            continue
        key_id = receipt.get("verifier_key_id")
        if not isinstance(key_id, str) or not key_id:
            errors.append(f"{record.get('evidence_id', '<unknown>')}: missing verifier_key_id")
            continue
        required_ids.add(key_id)

    trusted_public_keys: dict[str, bytes] = {}
    for key_id in sorted(required_ids):
        entry = entries.get(key_id)
        if entry is None:
            errors.append(f"verifier key {key_id} is absent from the signed policy")
            continue
        if entry.get("algorithm") != "Ed25519":
            errors.append(f"verifier key {key_id} does not declare Ed25519")
            continue
        scopes = entry.get("scopes")
        if not isinstance(scopes, list) or IDVN_IMPLEMENTATION_SCOPE not in scopes:
            errors.append(f"verifier key {key_id} is not authorized for {IDVN_IMPLEMENTATION_SCOPE}")
            continue
        try:
            not_before = _instant(entry.get("not_before"), f"{key_id}.not_before")
            not_after = _instant(entry.get("not_after"), f"{key_id}.not_after")
            if not_before >= not_after:
                raise ValueError(f"verifier key {key_id} has an invalid validity interval")
            if now < not_before:
                raise ValueError(f"verifier key {key_id} is not yet valid")
            if now >= not_after:
                raise ValueError(f"verifier key {key_id} is expired")
            revoked_at = entry.get("revoked_at")
            if revoked_at is not None and now >= _instant(revoked_at, f"{key_id}.revoked_at"):
                raise ValueError(f"verifier key {key_id} is revoked")
            encoded = entry.get("public_key_base64")
            if not isinstance(encoded, str) or not encoded:
                raise ValueError(f"verifier key {key_id} has no public key")
            raw = base64.b64decode(encoded, validate=True)
            if len(raw) != 32:
                raise ValueError(f"verifier key {key_id} must contain a 32-byte Ed25519 key")
            trusted_public_keys[key_id] = raw
        except (ValueError, TypeError, binascii.Error) as exc:
            errors.append(str(exc))

    return {
        "valid": not errors,
        "status": "SIGNED_POLICY_KEYS_RESOLVED" if not errors else "BLOCKED",
        "trusted_public_keys": trusted_public_keys if not errors else {},
        "resolved_key_ids": sorted(trusted_public_keys) if not errors else [],
        "required_scope": IDVN_IMPLEMENTATION_SCOPE,
        "verification_time": verification_time,
        "policy_id": policy.get("policy_id"),
        "policy_sequence": history.get("latest_sequence"),
        "policy_snapshot_sha256": history.get("latest_snapshot_sha256"),
        "root_signatures_valid": history.get("root_signatures_valid") is True,
        "revocations_monotonic": history.get("revocations_monotonic") is True,
        "anti_rollback_state_persisted": False,
        "root_owner_identity_authenticated": False,
        "trusted_timestamp_established": False,
        "errors": errors,
        "policy_history": history,
    }


def assess_discovery_network_with_signed_policy(
    claim: Mapping[str, Any],
    evidence_records: Sequence[Mapping[str, Any]],
    *,
    required_lanes: Sequence[str],
    gateway: Any,
    dossier_digest: str,
    signed_policy_snapshots: Sequence[Mapping[str, Any]],
    trusted_root_public_key: Any,
    verification_time: str,
    minimum_sequence: int = 1,
    trusted_reproduction_verifier_keys: Mapping[str, Mapping[str, str]] | None = None,
    trusted_reproduction_registry: Mapping[str, Mapping[str, Any]] | None = None,
    human_acceptance: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Run the trusted-authority IDVN assessment using root-governed verifier keys."""
    resolved = resolve_idvn_verifier_keys(
        evidence_records=evidence_records,
        signed_policy_snapshots=signed_policy_snapshots,
        trusted_root_public_key=trusted_root_public_key,
        verification_time=verification_time,
        minimum_sequence=minimum_sequence,
    )
    if not resolved["valid"]:
        return {
            "status": "BLOCKED", "claim_accepted": False,
            "signed_policy_valid": False,
            "signed_policy": {key: value for key, value in resolved.items()
                              if key != "trusted_public_keys"},
            "errors": list(resolved["errors"]),
            "theorem_verified": False, "claim_promotion": False,
        }
    assessment = assess_discovery_network_with_trusted_authorities(
        claim, evidence_records,
        required_lanes=required_lanes,
        gateway=gateway,
        dossier_digest=dossier_digest,
        trusted_public_keys=resolved["trusted_public_keys"],
        trusted_reproduction_verifier_keys=trusted_reproduction_verifier_keys,
        trusted_reproduction_registry=trusted_reproduction_registry,
        human_acceptance=human_acceptance,
    )
    assessment["signed_policy_valid"] = True
    assessment["signed_policy"] = {
        key: value for key, value in resolved.items()
        if key not in {"trusted_public_keys", "policy_history"}
    }
    assessment["signed_policy"]["policy_history"] = resolved["policy_history"]
    assessment.setdefault("limitations", []).extend([
        "The root signature authenticates policy bytes to the caller-pinned key, not the root owner's real-world identity.",
        "The caller must persist and pin the latest policy sequence and digest; this adapter does not provide durable anti-rollback state.",
        "Verification time is caller-supplied and is not independently trusted.",
    ])
    return assessment



def assess_discovery_network_with_persisted_signed_policy(
    claim: Mapping[str, Any],
    evidence_records: Sequence[Mapping[str, Any]],
    *,
    required_lanes: Sequence[str],
    gateway: Any,
    dossier_digest: str,
    signed_policy_snapshots: Sequence[Mapping[str, Any]],
    trusted_root_public_key: Any,
    verification_time: str,
    policy_state_database: str,
    pinned_policy_sequence: int,
    pinned_policy_snapshot_sha256: str | None,
    trusted_reproduction_verifier_keys: Mapping[str, Mapping[str, str]] | None = None,
    trusted_reproduction_registry: Mapping[str, Mapping[str, Any]] | None = None,
    human_acceptance: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Assess IDVN only when the durable local policy head matches the external pin."""
    from .idvn_signed_policy_state import (
        IDVNPolicyStateError,
        verify_idvn_policy_head_pin,
    )

    try:
        pin = verify_idvn_policy_head_pin(
            database=policy_state_database,
            trusted_root_public_key=trusted_root_public_key,
            pinned_sequence=pinned_policy_sequence,
            pinned_snapshot_sha256=pinned_policy_snapshot_sha256,
        )
    except (IDVNPolicyStateError, OSError, ValueError) as exc:
        return {
            "status": "BLOCKED", "claim_accepted": False,
            "durable_anti_rollback_verified": False,
            "errors": [f"persistent policy-head verification failed: {exc}"],
            "theorem_verified": False, "claim_promotion": False,
        }
    if not pin["valid"]:
        return {
            "status": "BLOCKED", "claim_accepted": False,
            "durable_anti_rollback_verified": False,
            "policy_head": pin,
            "errors": ["local signed-policy head differs from independently retained external pin"],
            "theorem_verified": False, "claim_promotion": False,
        }
    assessment = assess_discovery_network_with_signed_policy(
        claim, evidence_records,
        required_lanes=required_lanes,
        gateway=gateway,
        dossier_digest=dossier_digest,
        signed_policy_snapshots=signed_policy_snapshots,
        trusted_root_public_key=trusted_root_public_key,
        verification_time=verification_time,
        minimum_sequence=pinned_policy_sequence,
        trusted_reproduction_verifier_keys=trusted_reproduction_verifier_keys,
        trusted_reproduction_registry=trusted_reproduction_registry,
        human_acceptance=human_acceptance,
    )
    if assessment.get("status") == "BLOCKED" or assessment.get("signed_policy_valid") is not True:
        assessment["durable_anti_rollback_verified"] = False
        return assessment
    history = assessment.get("signed_policy", {}).get("policy_history", {})
    if (history.get("latest_sequence"), history.get("latest_snapshot_sha256")) != (
        pinned_policy_sequence, pinned_policy_snapshot_sha256
    ):
        return {
            "status": "BLOCKED", "claim_accepted": False,
            "durable_anti_rollback_verified": False,
            "errors": ["verified policy history does not terminate at the externally pinned head"],
            "theorem_verified": False, "claim_promotion": False,
        }
    assessment["durable_anti_rollback_verified"] = True
    assessment["policy_head"] = pin
    assessment.setdefault("limitations", []).append(
        "The external anti-rollback pin is only as strong as its independent storage and update authorization."
    )
    return assessment
