"""Authority-signed, versioned ALR signer trust policy.

The policy is a signed snapshot, not an identity oracle or external anti-rollback
service. Callers must pin the authority public key and persist/compare the
accepted generation and digest outside attacker-writable policy storage.
"""
from __future__ import annotations

import base64
import binascii
from collections.abc import Mapping, Sequence
from datetime import datetime
import hashlib
import json
import re
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

POLICY_SCHEMA = "imia.alr-signer-trust-policy.v1"
ENROLLMENT_DOMAIN = b"IMIA-ALR-KEY-ENROLLMENT-V1\x00"
SIGNATURE_DOMAIN = b"IMIA-ALR-EVIDENCE-DIGEST-V1\x00"
ZERO_DIGEST = "0" * 64
_HEX = re.compile(r"^[0-9a-f]{64}$")
_ENTRY_FIELDS = {
    "key_id", "public_key_base64", "key_fingerprint_sha256", "scopes",
    "not_before", "not_after", "status", "effective_at", "lifecycle_reason",
    "proof_of_possession",
}


class ALRTrustPolicyError(ValueError):
    """Invalid ALR trust policy, lifecycle transition, or signer authorization."""


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ALRTrustPolicyError("policy data is not canonical JSON") from exc


def _instant(value: Any, label: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise ALRTrustPolicyError(f"{label} must be timezone-aware ISO-8601")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ALRTrustPolicyError(f"{label} is invalid") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ALRTrustPolicyError(f"{label} must include a timezone")
    return parsed


def _raw_public_key(private_or_public: Ed25519PrivateKey | Ed25519PublicKey) -> bytes:
    public = private_or_public.public_key() if isinstance(private_or_public, Ed25519PrivateKey) else private_or_public
    if not isinstance(public, Ed25519PublicKey):
        raise ALRTrustPolicyError("key must be Ed25519")
    return public.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def _decode_key(entry: Mapping[str, Any]) -> bytes:
    try:
        raw = base64.b64decode(entry["public_key_base64"], validate=True)
    except (KeyError, TypeError, ValueError, binascii.Error) as exc:
        raise ALRTrustPolicyError("public key must be valid base64") from exc
    if len(raw) != 32 or hashlib.sha256(raw).hexdigest() != entry.get("key_fingerprint_sha256"):
        raise ALRTrustPolicyError("public key length or fingerprint mismatch")
    return raw


def _pop_message(policy_id: str, key_id: str, fingerprint: str,
                 scopes: list[str], not_before: str, not_after: str) -> bytes:
    body = {"policy_id": policy_id, "key_id": key_id, "key_fingerprint_sha256": fingerprint,
            "scopes": scopes, "not_before": not_before, "not_after": not_after}
    return ENROLLMENT_DOMAIN + _canonical(body)


def create_alr_key_entry(*, policy_id: str, key_id: str, signer_private_key: Ed25519PrivateKey,
                         scopes: Sequence[str], not_before: str, not_after: str) -> dict[str, Any]:
    """Create a key entry with signer proof-of-possession; authority admission is separate."""
    if not isinstance(signer_private_key, Ed25519PrivateKey):
        raise ALRTrustPolicyError("signer_private_key must be Ed25519")
    if not isinstance(key_id, str) or not key_id.strip():
        raise ALRTrustPolicyError("key_id is required")
    if not isinstance(policy_id, str) or not policy_id.strip():
        raise ALRTrustPolicyError("policy_id is required")
    if isinstance(scopes, (str, bytes)) or not isinstance(scopes, Sequence):
        raise ALRTrustPolicyError("scopes must be a sequence")
    if any(not isinstance(x, str) or not x.strip() for x in scopes):
        raise ALRTrustPolicyError("scopes must contain non-empty strings")
    normalized = sorted(set(scopes))
    if not normalized:
        raise ALRTrustPolicyError("scopes must contain non-empty strings")
    if _instant(not_before, "not_before") >= _instant(not_after, "not_after"):
        raise ALRTrustPolicyError("key validity interval must be increasing")
    raw = _raw_public_key(signer_private_key)
    fingerprint = hashlib.sha256(raw).hexdigest()
    proof = signer_private_key.sign(_pop_message(policy_id, key_id, fingerprint, normalized,
                                                  not_before, not_after))
    return {"key_id": key_id, "public_key_base64": base64.b64encode(raw).decode("ascii"),
            "key_fingerprint_sha256": fingerprint, "scopes": normalized,
            "not_before": not_before, "not_after": not_after, "status": "ACTIVE",
            "effective_at": None, "lifecycle_reason": None,
            "proof_of_possession": base64.b64encode(proof).decode("ascii")}


def create_alr_trust_policy(*, policy_id: str, generation: int, previous_digest: str,
                            issued_at: str, entries: Sequence[Mapping[str, Any]],
                            authority_private_key: Ed25519PrivateKey) -> dict[str, Any]:
    """Create the next authority-signed immutable policy snapshot."""
    if not isinstance(authority_private_key, Ed25519PrivateKey):
        raise ALRTrustPolicyError("authority_private_key must be Ed25519")
    if not isinstance(policy_id, str) or not policy_id.strip():
        raise ALRTrustPolicyError("policy_id is required")
    if type(generation) is not int or generation < 1:
        raise ALRTrustPolicyError("generation must be a positive integer")
    if not isinstance(previous_digest, str) or not _HEX.fullmatch(previous_digest):
        raise ALRTrustPolicyError("previous_digest must be a lowercase SHA-256 digest")
    _instant(issued_at, "issued_at")
    if isinstance(entries, (str, bytes)) or not isinstance(entries, Sequence):
        raise ALRTrustPolicyError("entries must be a sequence")
    normalized = [dict(item) for item in entries]
    ids = [item.get("key_id") for item in normalized]
    if any(not isinstance(x, str) or not x.strip() for x in ids) or len(ids) != len(set(ids)):
        raise ALRTrustPolicyError("key IDs must be non-empty and unique")
    body = {"schema": POLICY_SCHEMA, "policy_id": policy_id, "generation": generation,
            "previous_digest": previous_digest, "issued_at": issued_at,
            "entries": sorted(normalized, key=lambda x: x["key_id"]),
            "authority_key_fingerprint_sha256": hashlib.sha256(_raw_public_key(authority_private_key)).hexdigest()}
    digest = hashlib.sha256(_canonical(body)).hexdigest()
    signed = dict(body, policy_digest_sha256=digest)
    signed["authority_signature"] = base64.b64encode(
        authority_private_key.sign(_canonical(signed))
    ).decode("ascii")
    return signed


def verify_alr_trust_policy(*, policy: Mapping[str, Any],
                            authority_public_key: Ed25519PublicKey,
                            minimum_generation: int = 1,
                            expected_previous_digest: str | None = None) -> dict[str, Any]:
    """Verify policy authority signature, PoP, schema, and optional anti-rollback pins."""
    try:
        if not isinstance(policy, Mapping) or policy.get("schema") != POLICY_SCHEMA:
            raise ALRTrustPolicyError("unsupported ALR trust policy schema")
        required = {"schema", "policy_id", "generation", "previous_digest", "issued_at",
                    "entries", "authority_key_fingerprint_sha256", "policy_digest_sha256",
                    "authority_signature"}
        if set(policy) != required:
            raise ALRTrustPolicyError("policy fields are missing or unexpected")
        if not isinstance(authority_public_key, Ed25519PublicKey):
            raise ALRTrustPolicyError("authority_public_key must be Ed25519")
        if not isinstance(policy["policy_id"], str) or not policy["policy_id"].strip():
            raise ALRTrustPolicyError("policy_id must be non-empty")
        if not isinstance(policy["previous_digest"], str) or not _HEX.fullmatch(policy["previous_digest"]):
            raise ALRTrustPolicyError("previous_digest must be a lowercase SHA-256 digest")
        if type(minimum_generation) is not int or minimum_generation < 1:
            raise ALRTrustPolicyError("minimum_generation must be a positive integer")
        generation = policy["generation"]
        if type(generation) is not int or generation < minimum_generation:
            raise ALRTrustPolicyError("policy generation is below the pinned minimum")
        if expected_previous_digest is not None and policy["previous_digest"] != expected_previous_digest:
            raise ALRTrustPolicyError("policy predecessor differs from the pinned head")
        if generation == 1 and policy["previous_digest"] != ZERO_DIGEST:
            raise ALRTrustPolicyError("genesis policy must use the zero predecessor")
        if generation > 1 and policy["previous_digest"] == ZERO_DIGEST:
            raise ALRTrustPolicyError("successor policy must link to a predecessor")
        _instant(policy["issued_at"], "issued_at")
        authority_raw = _raw_public_key(authority_public_key)
        if policy["authority_key_fingerprint_sha256"] != hashlib.sha256(authority_raw).hexdigest():
            raise ALRTrustPolicyError("policy authority fingerprint mismatch")
        entries = policy["entries"]
        if not isinstance(entries, list):
            raise ALRTrustPolicyError("policy entries must be a list")
        ids = []
        for entry in entries:
            if not isinstance(entry, Mapping) or set(entry) != _ENTRY_FIELDS:
                raise ALRTrustPolicyError("key entry fields are missing or unexpected")
            key_id = entry["key_id"]
            if not isinstance(key_id, str) or not key_id.strip():
                raise ALRTrustPolicyError("key_id must be non-empty")
            ids.append(key_id)
            raw = _decode_key(entry)
            scopes = entry["scopes"]
            if not isinstance(scopes, list) or not scopes or scopes != sorted(set(scopes)) or any(
                not isinstance(x, str) or not x.strip() for x in scopes
            ):
                raise ALRTrustPolicyError("key scopes must be sorted, unique, non-empty strings")
            start, end = _instant(entry["not_before"], "not_before"), _instant(entry["not_after"], "not_after")
            if start >= end:
                raise ALRTrustPolicyError("key validity interval must be increasing")
            status = entry["status"]
            if status not in {"ACTIVE", "RETIRED", "REVOKED"}:
                raise ALRTrustPolicyError("unsupported key lifecycle status")
            if status == "ACTIVE":
                if entry["effective_at"] is not None or entry["lifecycle_reason"] is not None:
                    raise ALRTrustPolicyError("active key cannot have lifecycle metadata")
            else:
                _instant(entry["effective_at"], "effective_at")
                if not isinstance(entry["lifecycle_reason"], str) or not entry["lifecycle_reason"].strip():
                    raise ALRTrustPolicyError("retired/revoked key requires a reason")
            try:
                proof = base64.b64decode(entry["proof_of_possession"], validate=True)
                Ed25519PublicKey.from_public_bytes(raw).verify(
                    proof, _pop_message(policy["policy_id"], key_id,
                        entry["key_fingerprint_sha256"], scopes, entry["not_before"], entry["not_after"]))
            except (ValueError, TypeError, binascii.Error, InvalidSignature) as exc:
                raise ALRTrustPolicyError("key proof-of-possession is invalid") from exc
        if len(ids) != len(set(ids)):
            raise ALRTrustPolicyError("key IDs must be unique")
        body = {k: v for k, v in policy.items()
                if k not in {"policy_digest_sha256", "authority_signature"}}
        digest = hashlib.sha256(_canonical(body)).hexdigest()
        if policy["policy_digest_sha256"] != digest:
            raise ALRTrustPolicyError("policy digest mismatch")
        signed = dict(body, policy_digest_sha256=digest)
        try:
            signature = base64.b64decode(policy["authority_signature"], validate=True)
            authority_public_key.verify(signature, _canonical(signed))
        except (ValueError, TypeError, binascii.Error, InvalidSignature) as exc:
            raise ALRTrustPolicyError("policy authority signature is invalid") from exc
        return {"valid": True, "generation": generation, "policy_id": policy["policy_id"],
                "policy_digest_sha256": digest, "key_count": len(entries),
                "authority_identity_authenticated": False, "trusted_time_established": False,
                "external_anti_rollback_anchor_required": True}
    except (ALRTrustPolicyError, KeyError, TypeError, ValueError) as exc:
        return {"valid": False, "errors": [str(exc)], "authority_identity_authenticated": False,
                "trusted_time_established": False, "external_anti_rollback_anchor_required": True}


def authorize_alr_signer(*, policy: Mapping[str, Any], authority_public_key: Ed25519PublicKey,
                         key_id: str, required_scope: str, verification_time: str,
                         minimum_generation: int = 1,
                         expected_previous_digest: str | None = None,
                         historical: bool = False) -> dict[str, Any]:
    """Resolve key role/scope and lifecycle status under one verified policy snapshot."""
    verified = verify_alr_trust_policy(policy=policy, authority_public_key=authority_public_key,
        minimum_generation=minimum_generation, expected_previous_digest=expected_previous_digest)
    if not verified["valid"]:
        return {"authorized": False, "errors": verified["errors"], "policy": verified}
    try:
        if not isinstance(key_id, str) or not key_id:
            raise ALRTrustPolicyError("key_id is required")
        if not isinstance(required_scope, str) or not required_scope:
            raise ALRTrustPolicyError("required_scope is required")
        when = _instant(verification_time, "verification_time")
        matches = [entry for entry in policy["entries"] if entry["key_id"] == key_id]
        if len(matches) != 1:
            raise ALRTrustPolicyError("key ID must resolve exactly once")
        entry = matches[0]
        if required_scope not in entry["scopes"]:
            raise ALRTrustPolicyError("key role/scope is not authorized")
        if when < _instant(entry["not_before"], "not_before") or when >= _instant(entry["not_after"], "not_after"):
            raise ALRTrustPolicyError("key is outside its validity interval")
        if entry["status"] != "ACTIVE":
            if not historical or when >= _instant(entry["effective_at"], "effective_at"):
                raise ALRTrustPolicyError(f"key is {entry['status'].lower()} for this operation")
        raw = _decode_key(entry)
        return {"authorized": True, "key_id": key_id, "public_key_base64": entry["public_key_base64"],
                "key_fingerprint_sha256": entry["key_fingerprint_sha256"],
                "policy_id": policy["policy_id"], "policy_generation": policy["generation"],
                "policy_digest_sha256": policy["policy_digest_sha256"],
                "required_scope": required_scope, "historical_status_evaluation": entry["status"] != "ACTIVE",
                "trusted_timestamp_established": False, "signer_identity_authenticated": False}
    except (ALRTrustPolicyError, KeyError, TypeError, ValueError) as exc:
        return {"authorized": False, "errors": [str(exc)], "policy": verified}


def verify_alr_digest_signature(*, bundle_content_digest: str, signature_base64: str,
                                authorization: Mapping[str, Any]) -> dict[str, Any]:
    """Verify a detached ALR signature after independent policy authorization."""
    try:
        if not isinstance(authorization, Mapping) or authorization.get("authorized") is not True:
            raise ALRTrustPolicyError("signer is not authorized by a verified trust policy")
        if not isinstance(bundle_content_digest, str) or not _HEX.fullmatch(bundle_content_digest):
            raise ALRTrustPolicyError("bundle content digest must be lowercase SHA-256 hex")
        signature = base64.b64decode(signature_base64, validate=True)
        if len(signature) != 64:
            raise ALRTrustPolicyError("Ed25519 signature must be 64 bytes")
        entry = {"public_key_base64": authorization["public_key_base64"],
                 "key_fingerprint_sha256": authorization["key_fingerprint_sha256"]}
        Ed25519PublicKey.from_public_bytes(_decode_key(entry)).verify(
            signature, bundle_content_digest.encode("ascii"))
        return {"valid": True, "authentication": "ED25519_SIGNATURE_VERIFIED",
                "policy_id": authorization["policy_id"],
                "policy_generation": authorization["policy_generation"],
                "policy_digest_sha256": authorization["policy_digest_sha256"],
                "key_id": authorization["key_id"], "required_scope": authorization["required_scope"],
                "scientific_truth_established": False, "physical_reproducibility_established": False}
    except (ALRTrustPolicyError, KeyError, TypeError, ValueError, binascii.Error, InvalidSignature) as exc:
        return {"valid": False, "errors": [str(exc)], "scientific_truth_established": False,
                "physical_reproducibility_established": False}


def transition_alr_key_entry(entry: Mapping[str, Any], *, new_status: str,
                             effective_at: str, reason: str) -> dict[str, Any]:
    """Create a successor-snapshot lifecycle record; never mutate prior history."""
    if not isinstance(entry, Mapping) or set(entry) != _ENTRY_FIELDS:
        raise ALRTrustPolicyError("existing key entry has an invalid shape")
    if entry.get("status") != "ACTIVE":
        raise ALRTrustPolicyError("only an active key can be retired or revoked")
    if new_status not in {"RETIRED", "REVOKED"}:
        raise ALRTrustPolicyError("new_status must be RETIRED or REVOKED")
    _instant(effective_at, "effective_at")
    if not isinstance(reason, str) or not reason.strip():
        raise ALRTrustPolicyError("lifecycle reason is required")
    updated = dict(entry)
    updated["status"] = new_status
    updated["effective_at"] = effective_at
    updated["lifecycle_reason"] = reason.strip()
    return updated
