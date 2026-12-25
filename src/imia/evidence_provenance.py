"""Verify signed provenance attestations for research evidence artifacts.

Uses Ed25519 signatures over canonical JSON. A passing result establishes
cryptographic consistency with a configured trust key, not the truth of the
claim or correctness of the upstream workflow.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

_SCHEMA = "imia.evidence-provenance-attestation.v1"
_HEX = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_PAYLOAD_FIELDS = (
    "schema", "attestation_id", "issuer", "key_id", "workflow", "run_id",
    "source_commit", "subject_name", "subject_sha256", "dependency_lock_sha256",
    "issued_at", "expires_at",
)

def _canonical(value: Mapping[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")

def _timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)

def _decode(value: Any, field: str, expected: int | None = None) -> bytes:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field} must be base64 text")
    try:
        decoded = base64.b64decode(value, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise ValueError(f"{field} is not valid base64") from exc
    if expected is not None and len(decoded) != expected:
        raise ValueError(f"{field} must decode to {expected} bytes")
    return decoded

def verify_evidence_provenance(
    attestation: Mapping[str, Any], *, trust_store: Mapping[str, Any],
    expected_commit: str, expected_subject_sha256: str,
    expected_dependency_lock_sha256: str, expected_workflow: str,
    revoked_attestation_ids: set[str] | frozenset[str] = frozenset(),
    now: datetime | None = None,
) -> dict[str, Any]:
    """Verify signature, trust binding, freshness, revocation, and artifact digests."""
    if not isinstance(attestation, Mapping) or not isinstance(trust_store, Mapping):
        raise TypeError("attestation and trust_store must be mappings")
    for name, value in (("expected_commit", expected_commit), ("expected_workflow", expected_workflow)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be non-empty text")
    for name, value in (("expected_subject_sha256", expected_subject_sha256), ("expected_dependency_lock_sha256", expected_dependency_lock_sha256)):
        if not isinstance(value, str) or not _HEX.fullmatch(value):
            raise ValueError(f"{name} must be a lowercase SHA-256 digest")
    if not _COMMIT.fullmatch(expected_commit):
        raise ValueError("expected_commit must be a 40- or 64-character lowercase commit hash")
    item = dict(attestation)
    allowed_fields = set(_PAYLOAD_FIELDS) | {"signature"}
    if set(item) != allowed_fields:
        raise ValueError("attestation fields do not match the declared schema")
    if item.get("schema") != _SCHEMA:
        raise ValueError(f"schema must equal {_SCHEMA}")
    missing = [field for field in _PAYLOAD_FIELDS if field not in item]
    if missing:
        raise ValueError("missing attestation fields: " + ", ".join(missing))
    attestation_id = item["attestation_id"]
    issuer, key_id, workflow, run_id = (item[k] for k in ("issuer", "key_id", "workflow", "run_id"))
    if any(not isinstance(v, str) or not v.strip() for v in (attestation_id, issuer, key_id, workflow, run_id)):
        raise ValueError("attestation identity fields must be non-empty strings")
    for field in ("source_commit",):
        if not isinstance(item[field], str) or not _COMMIT.fullmatch(item[field]):
            raise ValueError(f"{field} must be a valid commit hash")
    for field in ("subject_sha256", "dependency_lock_sha256"):
        if not isinstance(item[field], str) or not _HEX.fullmatch(item[field]):
            raise ValueError(f"{field} must be a lowercase SHA-256 digest")
    if not isinstance(item["subject_name"], str) or not item["subject_name"].strip():
        raise ValueError("subject_name must be non-empty text")
    issued = _timestamp(item["issued_at"], "issued_at")
    expires = _timestamp(item["expires_at"], "expires_at")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    current = current.astimezone(timezone.utc)
    trust = trust_store.get(key_id)
    blockers: list[str] = []
    if not isinstance(trust, Mapping):
        blockers.append("UNTRUSTED_SIGNING_KEY")
    else:
        if trust.get("revoked") is True:
            blockers.append("SIGNING_KEY_REVOKED")
        if trust.get("issuer") != issuer:
            blockers.append("ISSUER_NOT_BOUND_TO_TRUST_KEY")
        allowed = trust.get("allowed_workflows")
        if not isinstance(allowed, list) or workflow not in allowed:
            blockers.append("WORKFLOW_NOT_AUTHORIZED_FOR_KEY")
    if attestation_id in revoked_attestation_ids:
        blockers.append("ATTESTATION_REVOKED")
    if expires <= issued:
        blockers.append("INVALID_ATTESTATION_VALIDITY_INTERVAL")
    if issued > current:
        blockers.append("ATTESTATION_NOT_YET_VALID")
    if expires <= current:
        blockers.append("ATTESTATION_EXPIRED")
    if item["source_commit"] != expected_commit:
        blockers.append("SOURCE_COMMIT_MISMATCH")
    if item["subject_sha256"] != expected_subject_sha256:
        blockers.append("SUBJECT_ARTIFACT_DIGEST_MISMATCH")
    if item["dependency_lock_sha256"] != expected_dependency_lock_sha256:
        blockers.append("DEPENDENCY_LOCK_DIGEST_MISMATCH")
    if workflow != expected_workflow:
        blockers.append("EXPECTED_WORKFLOW_MISMATCH")
    signature_text = item.get("signature")
    signature_ok = False
    if isinstance(trust, Mapping):
        try:
            from cryptography.exceptions import InvalidSignature
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            public_key = Ed25519PublicKey.from_public_bytes(_decode(trust.get("public_key_b64"), "public_key_b64", 32))
            signature = _decode(signature_text, "signature", 64)
            payload = {field: item[field] for field in _PAYLOAD_FIELDS}
            public_key.verify(signature, _canonical(payload))
            signature_ok = True
        except ImportError:
            blockers.append("CRYPTOGRAPHY_DEPENDENCY_UNAVAILABLE")
        except (InvalidSignature, ValueError, TypeError):
            blockers.append("SIGNATURE_INVALID")
    if not signature_ok and "SIGNATURE_INVALID" not in blockers and "CRYPTOGRAPHY_DEPENDENCY_UNAVAILABLE" not in blockers:
        blockers.append("SIGNATURE_NOT_VERIFIED")
    result = {
        "schema": "imia.evidence-provenance-verification.v1",
        "attestation_id": attestation_id, "key_id": key_id, "issuer": issuer,
        "workflow": workflow, "run_id": run_id, "source_commit": item["source_commit"],
        "subject_name": item["subject_name"], "subject_sha256": item["subject_sha256"],
        "dependency_lock_sha256": item["dependency_lock_sha256"],
        "status": "VERIFIED" if not blockers else "BLOCKED",
        "signature_verified": signature_ok, "blockers": sorted(set(blockers)),
        "limits": {
            "workflow_execution_independently_replayed": False,
            "artifact_contents_independently_recomputed": False,
            "reviewer_identity_authenticated": False,
            "scientific_or_mathematical_claim_validated": False,
        },
    }
    result["verification_fingerprint"] = hashlib.sha256(_canonical(result)).hexdigest()
    return result

def verify_provenance_result_fingerprint(record: Mapping[str, Any]) -> bool:
    """Check result integrity; this is not a signature or provenance check."""
    if not isinstance(record, Mapping):
        return False
    item = dict(record)
    supplied = item.pop("verification_fingerprint", None)
    if not isinstance(supplied, str) or not _HEX.fullmatch(supplied):
        return False
    try:
        return supplied == hashlib.sha256(_canonical(item)).hexdigest()
    except (TypeError, ValueError):
        return False
