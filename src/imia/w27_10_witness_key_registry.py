"""W27.10 signed witness-key registry, role governance, and revocation checks.

Registry signatures establish integrity relative to a caller-pinned authority key.
They do not authenticate the authority's real-world identity or trusted time.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey, Ed25519PublicKey,
)

from imia.w27_9_witnessed_recovery_evidence import (
    verify_witnessed_recovery_evidence,
)

REGISTRY_SCHEMA = "imia.w27-10-witness-key-registry.v1"
_HEX = re.compile(r"^[0-9a-f]{64}$")


class WitnessRegistryError(ValueError):
    """Invalid witness registry, key lifecycle, or registry-bound evidence."""


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise WitnessRegistryError(f"non-canonical registry data: {exc}") from exc


def _instant(value: Any, label: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise WitnessRegistryError(f"{label} must be timezone-aware ISO-8601")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise WitnessRegistryError(f"{label} is invalid") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise WitnessRegistryError(f"{label} must include a timezone")
    return parsed


def _nonempty(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise WitnessRegistryError(f"{label} must be non-empty")
    return value.strip()


def _raw_public_key(key: Ed25519PublicKey) -> bytes:
    if not isinstance(key, Ed25519PublicKey):
        raise WitnessRegistryError("witness key must be Ed25519 public key")
    return key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def _key_fingerprint(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _normalize_entry(entry: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(entry, Mapping):
        raise WitnessRegistryError("each registry entry must be an object")
    required = {"witness_id", "role", "administration_domain", "public_key",
                "key_fingerprint", "not_before", "status", "revoked_at", "revocation_reason"}
    if set(entry) != required:
        raise WitnessRegistryError("registry entry fields are missing or unexpected")
    wid = _nonempty(entry["witness_id"], "witness_id")
    role = _nonempty(entry["role"], "role")
    if role != "independent_observer":
        raise WitnessRegistryError("unsupported witness role")
    domain = _nonempty(entry["administration_domain"], "administration_domain")
    _instant(entry["not_before"], "not_before")
    try:
        raw = base64.b64decode(entry["public_key"], validate=True)
    except (ValueError, TypeError) as exc:
        raise WitnessRegistryError("public_key must be base64 raw Ed25519 key") from exc
    if len(raw) != 32 or _key_fingerprint(raw) != entry["key_fingerprint"]:
        raise WitnessRegistryError("witness public-key fingerprint mismatch")
    if entry["status"] not in {"active", "revoked"}:
        raise WitnessRegistryError("witness status must be active or revoked")
    if entry["status"] == "revoked":
        _instant(entry["revoked_at"], "revoked_at")
        _nonempty(entry["revocation_reason"], "revocation_reason")
        if _instant(entry["revoked_at"], "revoked_at") < _instant(entry["not_before"], "not_before"):
            raise WitnessRegistryError("revocation precedes key activation")
    elif entry["revoked_at"] is not None or entry["revocation_reason"] is not None:
        raise WitnessRegistryError("active key cannot carry revocation metadata")
    return dict(entry)


def create_signed_witness_registry(*, registry_id: str, generation: int,
                                   issued_at: str, entries: Sequence[Mapping[str, Any]],
                                   authority_private_key: Ed25519PrivateKey) -> dict[str, Any]:
    """Create an authority-signed, generation-numbered registry snapshot."""
    if not isinstance(authority_private_key, Ed25519PrivateKey):
        raise WitnessRegistryError("authority_private_key must be Ed25519")
    rid = _nonempty(registry_id, "registry_id")
    if isinstance(generation, bool) or not isinstance(generation, int) or generation < 1:
        raise WitnessRegistryError("generation must be a positive integer")
    _instant(issued_at, "issued_at")
    if isinstance(entries, (str, bytes)) or not isinstance(entries, Sequence):
        raise WitnessRegistryError("entries must be a sequence")
    normalized = [_normalize_entry(item) for item in entries]
    ids = [item["witness_id"] for item in normalized]
    if len(ids) != len(set(ids)):
        raise WitnessRegistryError("duplicate witness ID in registry")
    domains = [item["administration_domain"] for item in normalized]
    if len(domains) != len(set(domains)):
        raise WitnessRegistryError("duplicate witness administration domain")
    body = {"schema": REGISTRY_SCHEMA, "registry_id": rid, "generation": generation,
            "issued_at": issued_at, "entries": sorted(normalized, key=lambda x: x["witness_id"])}
    body["authority_key_fingerprint"] = _key_fingerprint(_raw_public_key(authority_private_key.public_key()))
    body["registry_sha256"] = hashlib.sha256(_canonical(body)).hexdigest()
    body["authority_signature"] = base64.b64encode(
        authority_private_key.sign(_canonical(body))
    ).decode("ascii")
    return body


def verify_signed_witness_registry(*, registry: Mapping[str, Any],
                                   authority_public_key: Ed25519PublicKey,
                                   minimum_generation: int = 1) -> dict[str, Any]:
    """Verify exact schema, registry digest, authority signature, and generation."""
    try:
        if not isinstance(authority_public_key, Ed25519PublicKey):
            raise WitnessRegistryError("authority_public_key must be Ed25519")
        if not isinstance(registry, Mapping) or registry.get("schema") != REGISTRY_SCHEMA:
            raise WitnessRegistryError("unsupported witness registry schema")
        required = {"schema", "registry_id", "generation", "issued_at", "entries",
                    "authority_key_fingerprint", "registry_sha256", "authority_signature"}
        if set(registry) != required:
            raise WitnessRegistryError("registry fields are missing or unexpected")
        generation = registry.get("generation")
        if isinstance(generation, bool) or not isinstance(generation, int) or generation < minimum_generation:
            raise WitnessRegistryError("registry generation is below the required minimum")
        _nonempty(registry.get("registry_id"), "registry_id")
        _instant(registry.get("issued_at"), "issued_at")
        expected_fp = _key_fingerprint(_raw_public_key(authority_public_key))
        if registry.get("authority_key_fingerprint") != expected_fp:
            raise WitnessRegistryError("registry authority fingerprint mismatch")
        entries = registry.get("entries")
        if not isinstance(entries, list):
            raise WitnessRegistryError("registry entries must be a list")
        normalized = [_normalize_entry(item) for item in entries]
        ids = [item["witness_id"] for item in normalized]
        domains = [item["administration_domain"] for item in normalized]
        if len(ids) != len(set(ids)) or len(domains) != len(set(domains)):
            raise WitnessRegistryError("duplicate witness ID or administration domain")
        unsigned = {key: value for key, value in registry.items()
                    if key not in {"registry_sha256", "authority_signature"}}
        digest = hashlib.sha256(_canonical(unsigned)).hexdigest()
        if registry.get("registry_sha256") != digest:
            raise WitnessRegistryError("registry digest mismatch")
        signed = dict(unsigned, registry_sha256=digest)
        try:
            signature = base64.b64decode(registry.get("authority_signature", ""), validate=True)
            authority_public_key.verify(signature, _canonical(signed))
        except (ValueError, TypeError, InvalidSignature) as exc:
            raise WitnessRegistryError("registry authority signature invalid") from exc
        return {"valid": True, "errors": [], "registry_id": registry["registry_id"],
                "generation": generation, "registry_sha256": digest,
                "witness_count": len(entries), "trusted_time_established": False,
                "authority_identity_authenticated": False}
    except (WitnessRegistryError, TypeError, ValueError) as exc:
        return {"valid": False, "errors": [str(exc)], "trusted_time_established": False,
                "authority_identity_authenticated": False}


def verify_evidence_with_witness_registry(*, bundle: Mapping[str, Any],
        registry: Mapping[str, Any], authority_public_key: Ed25519PublicKey,
        minimum_generation: int = 1) -> dict[str, Any]:
    """Verify bundle signatures against governed keys and historical revocation state."""
    registry_result = verify_signed_witness_registry(
        registry=registry, authority_public_key=authority_public_key,
        minimum_generation=minimum_generation,
    )
    if not registry_result["valid"]:
        return {"valid": False, "errors": registry_result["errors"],
                "registry_generation": None, "real_world_rehearsal_execution_proven": False}
    entries = {entry["witness_id"]: entry for entry in registry["entries"]}
    public_keys = {}
    errors = []
    witnesses = bundle.get("witnesses") if isinstance(bundle, Mapping) else None
    if not isinstance(witnesses, list):
        return {"valid": False, "errors": ["bundle witnesses must be a list"],
                "registry_generation": registry_result["generation"],
                "real_world_rehearsal_execution_proven": False}
    for witness in witnesses:
        if not isinstance(witness, Mapping):
            errors.append("witness attestation must be an object")
            continue
        wid = witness.get("witness_id")
        entry = entries.get(wid)
        if entry is None:
            errors.append(f"witness {wid!r} is not present in signed registry")
            continue
        try:
            observed = _instant(witness.get("observed_at"), "witness observed_at")
            if observed < _instant(entry["not_before"], "witness key not_before"):
                raise WitnessRegistryError("witness attestation predates key activation")
            if witness.get("role") != entry["role"]:
                raise WitnessRegistryError("witness role is not authorized by registry")
            if witness.get("administration_domain") != entry["administration_domain"]:
                raise WitnessRegistryError("witness administration domain differs from registry")
            if entry["status"] == "revoked" and observed >= _instant(entry["revoked_at"], "revoked_at"):
                raise WitnessRegistryError("witness key was revoked at attestation time")
            raw = base64.b64decode(entry["public_key"], validate=True)
            public_keys[wid] = Ed25519PublicKey.from_public_bytes(raw)
        except (WitnessRegistryError, ValueError, TypeError) as exc:
            errors.append(f"witness {wid!r}: {exc}")
    if errors:
        return {"valid": False, "errors": errors,
                "registry_generation": registry_result["generation"],
                "registry_sha256": registry_result["registry_sha256"],
                "real_world_rehearsal_execution_proven": False}
    verified = verify_witnessed_recovery_evidence(
        bundle=bundle, witness_public_keys=public_keys
    )
    return {**verified, "errors": verified["errors"],
            "registry_generation": registry_result["generation"],
            "registry_sha256": registry_result["registry_sha256"],
            "authority_identity_authenticated": False,
            "trusted_time_established": False,
            "real_world_rehearsal_execution_proven": False}
