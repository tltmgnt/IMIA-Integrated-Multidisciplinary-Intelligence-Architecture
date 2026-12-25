"""Ed25519-signed provenance envelopes for reproduction evidence.

A valid signature proves that the holder of a supplied private key signed the
canonical envelope. Trust in the key-to-person mapping remains external.
"""
from __future__ import annotations

import base64
import hashlib
import json
from collections.abc import Mapping
from typing import Any

ATTESTATION_SCHEMA = "imia.w27-1-signed-reproduction-attestation.v1"


class SignedAttestationError(ValueError):
    """Raised when a signed reproduction attestation is malformed."""


def _canonical_bytes(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise SignedAttestationError(f"value is not canonical JSON: {exc}") from exc


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _public_key_bytes(public_key: Any) -> bytes:
    try:
        from cryptography.hazmat.primitives import serialization
        return public_key.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
    except (ImportError, AttributeError, TypeError, ValueError) as exc:
        raise SignedAttestationError("a valid Ed25519 public key is required") from exc


def _record_digest(record: Mapping[str, Any], field: str, label: str) -> str:
    claimed = record.get(field)
    payload = dict(record)
    payload.pop(field, None)
    actual = _sha256(_canonical_bytes(payload))
    if not isinstance(claimed, str) or claimed != actual:
        raise SignedAttestationError(f"{label} digest is missing or invalid")
    return claimed


def _payload(
    environment_snapshot: Mapping[str, Any],
    execution_evidence: Mapping[str, Any],
    key_id: str,
) -> dict[str, Any]:
    if not isinstance(environment_snapshot, Mapping):
        raise SignedAttestationError("environment_snapshot must be a mapping")
    if not isinstance(execution_evidence, Mapping):
        raise SignedAttestationError("execution_evidence must be a mapping")
    if not isinstance(key_id, str) or not key_id.strip():
        raise SignedAttestationError("key_id must be a non-empty string")
    snapshot_digest = _record_digest(environment_snapshot, "snapshot_sha256",
                                     "environment snapshot")
    evidence_digest = _record_digest(execution_evidence, "evidence_sha256",
                                     "execution evidence")
    package_digest = execution_evidence.get("package_sha256")
    if not isinstance(package_digest, str) or len(package_digest) != 64:
        raise SignedAttestationError("execution evidence has no valid package digest")
    return {
        "schema": ATTESTATION_SCHEMA,
        "key_id": key_id.strip(),
        "environment_snapshot_sha256": snapshot_digest,
        "execution_evidence_sha256": evidence_digest,
        "package_sha256": package_digest,
        "release_id": execution_evidence.get("release_id"),
        "manifest_sha256": execution_evidence.get("manifest_sha256"),
        "evaluation_sha256": execution_evidence.get("evaluation_sha256"),
        "outcome": execution_evidence.get("outcome"),
        "exit_code": execution_evidence.get("exit_code"),
        "execution_authenticated_by_key": True,
        "host_identity_authenticated": False,
        "key_owner_identity_authenticated": False,
        "trusted_timestamp_established": False,
        "independent_reproduction_established": False,
        "scientific_truth_established": False,
    }


def create_signed_reproduction_attestation(
    *,
    environment_snapshot: Mapping[str, Any],
    execution_evidence: Mapping[str, Any],
    private_key: Any,
    key_id: str,
) -> dict[str, Any]:
    """Sign an envelope binding a W26.17 snapshot and W26.15 evidence record."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    except ImportError as exc:
        raise SignedAttestationError(
            "Ed25519 support requires the optional cryptography dependency"
        ) from exc
    if not isinstance(private_key, Ed25519PrivateKey):
        raise SignedAttestationError("private_key must be an Ed25519 private key")
    payload = _payload(environment_snapshot, execution_evidence, key_id)
    public_bytes = _public_key_bytes(private_key.public_key())
    payload["public_key_sha256"] = _sha256(public_bytes)
    signature = private_key.sign(_canonical_bytes(payload))
    return {
        **payload,
        "signature_algorithm": "Ed25519",
        "signature_base64": base64.b64encode(signature).decode("ascii"),
        "attestation_sha256": _sha256(_canonical_bytes(payload) + signature),
    }


def verify_signed_reproduction_attestation(
    *,
    attestation: Mapping[str, Any],
    environment_snapshot: Mapping[str, Any],
    execution_evidence: Mapping[str, Any],
    trusted_public_key: Any,
    expected_key_id: str | None = None,
) -> dict[str, Any]:
    """Verify signature and exact bindings; caller supplies the trust anchor."""
    errors: list[str] = []
    if not isinstance(attestation, Mapping):
        return {"valid": False, "errors": ["attestation must be a mapping"]}
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        if not isinstance(trusted_public_key, Ed25519PublicKey):
            raise SignedAttestationError("trusted_public_key must be an Ed25519 public key")
        key_id = attestation.get("key_id")
        expected = _payload(environment_snapshot, execution_evidence, key_id)
        public_bytes = _public_key_bytes(trusted_public_key)
        expected["public_key_sha256"] = _sha256(public_bytes)
        payload = {
            key: value for key, value in attestation.items()
            if key not in {"signature_algorithm", "signature_base64", "attestation_sha256"}
        }
        if payload != expected:
            errors.append("attestation payload does not match supplied snapshot/evidence")
        if attestation.get("signature_algorithm") != "Ed25519":
            errors.append("unsupported signature algorithm")
        if expected_key_id is not None and key_id != expected_key_id:
            errors.append("attestation key_id does not match trusted key identifier")
        signature = base64.b64decode(attestation.get("signature_base64", ""), validate=True)
        if len(signature) != 64:
            errors.append("Ed25519 signature must be 64 bytes")
        if attestation.get("attestation_sha256") != _sha256(_canonical_bytes(payload) + signature):
            errors.append("attestation digest mismatch")
        # Verify the cryptographic signature even when another binding check
        # has already failed. This preserves the distinction between a payload
        # mismatch and a signature failure (for example, a wrong registry key).
        try:
            trusted_public_key.verify(signature, _canonical_bytes(payload))
        except Exception:
            errors.append("Ed25519 signature verification failed")
    except (ImportError, SignedAttestationError, ValueError, TypeError) as exc:
        errors.append(str(exc))
    return {
        "valid": not errors,
        "errors": errors,
        "key_id": attestation.get("key_id"),
        "public_key_sha256": attestation.get("public_key_sha256"),
        "execution_authenticated_by_key": not errors,
        "key_owner_identity_authenticated": False,
        "trusted_timestamp_established": False,
        "host_identity_authenticated": False,
        "scientific_truth_established": False,
    }
