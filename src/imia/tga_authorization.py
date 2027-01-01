"""Signed, digest-bound human authorization for TGA-Ω transformation proposals.

This records an authenticated review decision over one exact plan and one exact
static dry-run report. Approval is not execution authorization, independent
verification, TECT-X acceptance, or proof that the proposal is safe/correct.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from imia.tga_dry_run import validate_dry_run_evidence
from imia.tga_transformation_plan import validate_transformation_plan

AUTHORIZATION_SCHEMA = "imia.tga.authorization-receipt.v1"
DOMAIN = b"IMIA-TGA-OMEGA-AUTHORIZATION-V1\0"
_HEX_64 = re.compile(r"[0-9a-f]{64}\Z")
_HEX_128 = re.compile(r"[0-9a-f]{128}\Z")


class TgaAuthorizationError(ValueError):
    """Raised when a TGA authorization cannot be authenticated."""


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise TgaAuthorizationError("authorization payload must be finite JSON") from exc


def authorization_signing_payload(
    *, authorization_id: str, plan_digest: str, dry_run_digest: str,
    decision: str, authorized_by: str, issued_at: str, expires_at: str,
) -> bytes:
    """Return domain-separated canonical bytes that the human approver signs."""
    payload = {
        "schema": AUTHORIZATION_SCHEMA,
        "authorization_id": authorization_id,
        "purpose": "TGA_TRANSFORMATION_PLAN_REVIEW",
        "plan_digest": plan_digest,
        "dry_run_digest": dry_run_digest,
        "decision": decision,
        "authorized_by": authorized_by,
        "issued_at": issued_at,
        "expires_at": expires_at,
    }
    return DOMAIN + _canonical(payload)


def _utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str):
        raise TgaAuthorizationError(f"{field} must be an explicit UTC ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise TgaAuthorizationError(
            f"{field} must be an explicit UTC ISO-8601 timestamp"
        ) from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise TgaAuthorizationError(f"{field} must be an explicit UTC ISO-8601 timestamp")
    return parsed


def _verify_enrolled_key(
    *, key_id: str, signature_hex: str, message: bytes,
    authorized_by: str, registry_path: str | Path, verification_time: str,
    issued_at: str,
) -> None:
    if not isinstance(key_id, str) or not _HEX_64.fullmatch(key_id):
        raise TgaAuthorizationError("key_id must be 64 lowercase hexadecimal characters")
    if not isinstance(signature_hex, str) or not _HEX_128.fullmatch(signature_hex):
        raise TgaAuthorizationError("signature_hex must be 128 lowercase hexadecimal characters")
    instant = _utc(verification_time, "verification_time")
    issued = _utc(issued_at, "issued_at")
    try:
        registry = json.loads(Path(registry_path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise TgaAuthorizationError("trusted reviewer registry is unavailable or malformed") from exc
    if not isinstance(registry, dict) or registry.get("schema") != "imia.trusted_reviewer_keys.v1":
        raise TgaAuthorizationError("unsupported trusted reviewer registry schema")
    entries = registry.get("keys")
    if not isinstance(entries, list):
        raise TgaAuthorizationError("trusted reviewer registry keys must be a list")
    matches = [item for item in entries if isinstance(item, dict) and item.get("key_id") == key_id]
    if len(matches) != 1:
        raise TgaAuthorizationError("authorization key is unknown or duplicated")
    entry = matches[0]
    if entry.get("status") != "ACTIVE":
        raise TgaAuthorizationError("authorization key is not ACTIVE")
    try:
        start = _utc(entry["valid_from"], "key.valid_from")
        end = _utc(entry["valid_until"], "key.valid_until")
        if start >= end or not start <= issued < end or not start <= instant < end:
            raise TgaAuthorizationError("authorization key is outside its validity interval")
        revoked_at = entry.get("revoked_at")
        if revoked_at is not None:
            revoked = _utc(revoked_at, "key.revoked_at")
            if issued >= revoked:
                raise TgaAuthorizationError("authorization key was revoked at issuance time")
            if instant >= revoked:
                raise TgaAuthorizationError("authorization key was revoked at verification time")
    except KeyError as exc:
        raise TgaAuthorizationError("authorization key validity metadata is incomplete") from exc
    if entry.get("reviewer_full_name") != authorized_by:
        raise TgaAuthorizationError("authorized_by does not match the enrolled reviewer key")
    public_hex = entry.get("public_key_hex")
    if not isinstance(public_hex, str) or not _HEX_64.fullmatch(public_hex):
        raise TgaAuthorizationError("enrolled public key is malformed")
    public_bytes = bytes.fromhex(public_hex)
    if hashlib.sha256(public_bytes).hexdigest() != key_id:
        raise TgaAuthorizationError("authorization key fingerprint mismatch")
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        Ed25519PublicKey.from_public_bytes(public_bytes).verify(
            bytes.fromhex(signature_hex), message
        )
    except ImportError as exc:
        raise TgaAuthorizationError(
            "Ed25519 verification requires the optional cryptography dependency"
        ) from exc
    except (InvalidSignature, ValueError) as exc:
        raise TgaAuthorizationError("Ed25519 authorization signature verification failed") from exc


def create_tga_authorization_receipt(
    plan: Mapping[str, Any],
    dry_run_evidence: Mapping[str, Any],
    *,
    authorization_id: str,
    decision: str,
    authorized_by: str,
    key_id: str,
    signature_hex: str,
    issued_at: str,
    expires_at: str,
    verification_time: str,
    registry_path: str | Path,
) -> dict[str, Any]:
    """Verify a human-signed decision bound to exact plan and dry-run digests."""
    errors = validate_transformation_plan(plan)
    if errors:
        raise TgaAuthorizationError("plan is invalid: " + "; ".join(errors))
    errors = validate_dry_run_evidence(dry_run_evidence, plan=plan)
    if errors:
        raise TgaAuthorizationError("dry-run evidence is invalid: " + "; ".join(errors))
    for name, value in (("authorization_id", authorization_id), ("authorized_by", authorized_by)):
        if not isinstance(value, str) or not value or value.strip() != value:
            raise TgaAuthorizationError(f"{name} must be a non-empty trimmed string")
    if decision not in {"APPROVE_PLAN", "REJECT_PLAN"}:
        raise TgaAuthorizationError("decision must be APPROVE_PLAN or REJECT_PLAN")
    if decision == "APPROVE_PLAN" and dry_run_evidence.get("status") != "STATIC_ESTIMATE_WITHIN_DECLARED_BUDGET":
        raise TgaAuthorizationError("plan approval requires a valid within-budget static dry-run")
    issued = _utc(issued_at, "issued_at")
    expires = _utc(expires_at, "expires_at")
    verified = _utc(verification_time, "verification_time")
    if expires <= issued:
        raise TgaAuthorizationError("expires_at must be later than issued_at")
    if not issued <= verified < expires:
        raise TgaAuthorizationError("verification_time is outside the authorization validity interval")
    message = authorization_signing_payload(
        authorization_id=authorization_id,
        plan_digest=plan["plan_digest"],
        dry_run_digest=dry_run_evidence["simulation_digest"],
        decision=decision,
        authorized_by=authorized_by,
        issued_at=issued_at,
        expires_at=expires_at,
    )
    _verify_enrolled_key(
        key_id=key_id, signature_hex=signature_hex, message=message,
        authorized_by=authorized_by, registry_path=registry_path,
        verification_time=verification_time, issued_at=issued_at,
    )
    payload = {
        "schema": AUTHORIZATION_SCHEMA,
        "authorization_id": authorization_id,
        "purpose": "TGA_TRANSFORMATION_PLAN_REVIEW",
        "plan_id": plan["plan_id"],
        "plan_digest": plan["plan_digest"],
        "dry_run_digest": dry_run_evidence["simulation_digest"],
        "decision": decision,
        "authorized_by": authorized_by,
        "key_id": key_id,
        "signature_hex": signature_hex,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "verification_time": verification_time,
        "signature_verified": True,
        "authorization_status": "APPROVED_BOUND" if decision == "APPROVE_PLAN" else "REJECTED_BOUND",
        "execution": "NOT_AUTHORIZED",
        "independent_verification": "NOT_PERFORMED",
        "tect_x_decision": "NOT_ISSUED",
        "gap_closure": "NOT_AUTHORIZED",
    }
    payload["receipt_digest"] = hashlib.sha256(_canonical(payload)).hexdigest()
    return payload


def validate_tga_authorization_receipt(
    receipt: Any, plan: Mapping[str, Any], dry_run_evidence: Mapping[str, Any],
    *, registry_path: str | Path, verification_time: str,
) -> list[str]:
    """Revalidate bindings, signature, key policy, expiry, and authority boundaries."""
    if not isinstance(receipt, Mapping):
        return ["authorization receipt must be an object"]
    expected_fields = {
        "schema", "authorization_id", "purpose", "plan_id", "plan_digest",
        "dry_run_digest", "decision", "authorized_by", "key_id", "signature_hex",
        "issued_at", "expires_at", "verification_time", "signature_verified",
        "authorization_status", "execution", "independent_verification",
        "tect_x_decision", "gap_closure", "receipt_digest",
    }
    if set(receipt) != expected_fields:
        return ["authorization receipt fields do not match the versioned contract"]
    try:
        rebuilt = create_tga_authorization_receipt(
            plan, dry_run_evidence,
            authorization_id=receipt["authorization_id"],
            decision=receipt["decision"], authorized_by=receipt["authorized_by"],
            key_id=receipt["key_id"], signature_hex=receipt["signature_hex"],
            issued_at=receipt["issued_at"], expires_at=receipt["expires_at"],
            verification_time=verification_time, registry_path=registry_path,
        )
    except (KeyError, TgaAuthorizationError) as exc:
        return [str(exc)]
    if receipt.get("verification_time") != verification_time:
        return ["receipt verification_time does not match the requested verification instant"]
    if any(receipt.get(key) != value for key, value in rebuilt.items()):
        return ["authorization receipt does not match recomputed bindings or policy"]
    return []
