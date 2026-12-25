"""W27.11 hash-linked, authority-signed witness-registry checkpoints.

The chain detects local omission, reordering, replay, and forks relative to a
caller-pinned authority key and supplied complete history. It is not an
independent public transparency log and does not establish trusted time.
"""
from __future__ import annotations

import base64
import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from imia.w27_10_witness_key_registry import (
    verify_evidence_with_witness_registry,
    verify_signed_witness_registry,
)

CHECKPOINT_SCHEMA = "imia.w27-11-witness-registry-checkpoint.v1"
_GENESIS = "0" * 64


class WitnessCheckpointError(ValueError):
    """Invalid, incomplete, replayed, or forked witness-registry history."""


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise WitnessCheckpointError(f"non-canonical checkpoint data: {exc}") from exc


def _fingerprint(key: Ed25519PublicKey) -> str:
    if not isinstance(key, Ed25519PublicKey):
        raise WitnessCheckpointError("authority key must be Ed25519")
    raw = key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return hashlib.sha256(raw).hexdigest()


def _digest(value: Any, label: str) -> str:
    if not isinstance(value, str) or len(value) != 64:
        raise WitnessCheckpointError(f"{label} must be a SHA-256 hex digest")
    try:
        bytes.fromhex(value)
    except ValueError as exc:
        raise WitnessCheckpointError(f"{label} must be a SHA-256 hex digest") from exc
    if value.lower() != value:
        raise WitnessCheckpointError(f"{label} must use lowercase hex")
    return value


def create_registry_checkpoint(
    *,
    registry: Mapping[str, Any],
    authority_private_key: Ed25519PrivateKey,
    previous_checkpoint: Mapping[str, Any] | None = None,
    event_type: str = "snapshot",
) -> dict[str, Any]:
    """Create the next signed checkpoint for a verified registry generation.

    The first checkpoint must bind registry generation 1. Each subsequent
    checkpoint advances exactly one generation and links the prior checkpoint
    digest, preventing an internally supplied chain from silently skipping or
    reordering checkpoints.
    """
    if not isinstance(authority_private_key, Ed25519PrivateKey):
        raise WitnessCheckpointError("authority_private_key must be Ed25519")
    if event_type not in {"snapshot", "revocation"}:
        raise WitnessCheckpointError("event_type must be snapshot or revocation")
    authority_public_key = authority_private_key.public_key()
    registry_result = verify_signed_witness_registry(
        registry=registry, authority_public_key=authority_public_key,
    )
    if not registry_result.get("valid"):
        raise WitnessCheckpointError("registry is not valid under checkpoint authority")
    if previous_checkpoint is None:
        checkpoint_generation = 1
        previous_digest = _GENESIS
        if registry_result["generation"] != 1:
            raise WitnessCheckpointError("genesis checkpoint must bind registry generation 1")
        registry_id = registry_result["registry_id"]
    else:
        if not isinstance(previous_checkpoint, Mapping):
            raise WitnessCheckpointError("previous_checkpoint must be an object")
        checkpoint_generation = previous_checkpoint.get("checkpoint_generation")
        if isinstance(checkpoint_generation, bool) or not isinstance(checkpoint_generation, int):
            raise WitnessCheckpointError("previous checkpoint generation is invalid")
        checkpoint_generation += 1
        previous_digest = _digest(previous_checkpoint.get("checkpoint_sha256"),
                                  "previous checkpoint_sha256")
        registry_id = previous_checkpoint.get("registry_id")
        if registry_result["generation"] != checkpoint_generation:
            raise WitnessCheckpointError("registry generation must advance exactly one step")
        if previous_checkpoint.get("authority_key_fingerprint") != _fingerprint(authority_public_key):
            raise WitnessCheckpointError("previous checkpoint authority differs")
        if previous_checkpoint.get("registry_id") != registry_id:
            raise WitnessCheckpointError("registry ID changed within checkpoint chain")
    body = {
        "schema": CHECKPOINT_SCHEMA,
        "registry_id": registry_id,
        "checkpoint_generation": checkpoint_generation,
        "registry_generation": registry_result["generation"],
        "registry_sha256": registry_result["registry_sha256"],
        "previous_checkpoint_sha256": previous_digest,
        "authority_key_fingerprint": _fingerprint(authority_public_key),
        "issued_at": registry["issued_at"],
        "event_type": event_type,
    }
    digest = hashlib.sha256(_canonical(body)).hexdigest()
    signed = dict(body, checkpoint_sha256=digest)
    signature = authority_private_key.sign(_canonical(signed))
    return dict(signed, authority_signature=base64.b64encode(signature).decode("ascii"))


def verify_registry_checkpoint_chain(
    *,
    checkpoints: Sequence[Mapping[str, Any]],
    authority_public_key: Ed25519PublicKey,
    minimum_generation: int = 1,
) -> dict[str, Any]:
    """Verify a complete genesis-to-head checkpoint chain and all signatures."""
    try:
        if not isinstance(authority_public_key, Ed25519PublicKey):
            raise WitnessCheckpointError("authority_public_key must be Ed25519")
        if isinstance(minimum_generation, bool) or not isinstance(minimum_generation, int) or minimum_generation < 1:
            raise WitnessCheckpointError("minimum_generation must be a positive integer")
        if isinstance(checkpoints, (str, bytes)) or not isinstance(checkpoints, Sequence) or not checkpoints:
            raise WitnessCheckpointError("checkpoints must be a non-empty ordered sequence")
        expected_authority = _fingerprint(authority_public_key)
        previous_digest = _GENESIS
        registry_id = None
        previous_registry_generation = 0
        head = None
        for index, checkpoint in enumerate(checkpoints, start=1):
            if not isinstance(checkpoint, Mapping):
                raise WitnessCheckpointError("each checkpoint must be an object")
            required = {
                "schema", "registry_id", "checkpoint_generation", "registry_generation",
                "registry_sha256", "previous_checkpoint_sha256", "authority_key_fingerprint",
                "issued_at", "event_type", "checkpoint_sha256", "authority_signature",
            }
            if set(checkpoint) != required:
                raise WitnessCheckpointError("checkpoint fields are missing or unexpected")
            if checkpoint["schema"] != CHECKPOINT_SCHEMA:
                raise WitnessCheckpointError("unsupported checkpoint schema")
            checkpoint_generation = checkpoint["checkpoint_generation"]
            registry_generation = checkpoint["registry_generation"]
            if (isinstance(checkpoint_generation, bool)
                    or not isinstance(checkpoint_generation, int)
                    or checkpoint_generation != index):
                raise WitnessCheckpointError("checkpoint gap, duplicate, or reordered generation")
            if (isinstance(registry_generation, bool)
                    or not isinstance(registry_generation, int)
                    or registry_generation != index):
                raise WitnessCheckpointError("registry generation gap or replay")
            if not isinstance(checkpoint["registry_id"], str) or not checkpoint["registry_id"].strip():
                raise WitnessCheckpointError("registry_id must be non-empty")
            if not isinstance(checkpoint["issued_at"], str) or not checkpoint["issued_at"]:
                raise WitnessCheckpointError("issued_at must be a non-empty timestamp")
            if checkpoint["previous_checkpoint_sha256"] != previous_digest:
                raise WitnessCheckpointError("checkpoint chain link mismatch or fork")
            if checkpoint["authority_key_fingerprint"] != expected_authority:
                raise WitnessCheckpointError("checkpoint authority fingerprint mismatch")
            if checkpoint["event_type"] not in {"snapshot", "revocation"}:
                raise WitnessCheckpointError("unsupported checkpoint event type")
            if registry_id is None:
                registry_id = checkpoint["registry_id"]
            elif checkpoint["registry_id"] != registry_id:
                raise WitnessCheckpointError("registry ID changed within checkpoint chain")
            body = {key: value for key, value in checkpoint.items()
                    if key not in {"checkpoint_sha256", "authority_signature"}}
            digest = hashlib.sha256(_canonical(body)).hexdigest()
            if _digest(checkpoint["checkpoint_sha256"], "checkpoint_sha256") != digest:
                raise WitnessCheckpointError("checkpoint digest mismatch")
            signed = dict(body, checkpoint_sha256=digest)
            try:
                signature = base64.b64decode(checkpoint["authority_signature"], validate=True)
                authority_public_key.verify(signature, _canonical(signed))
            except (ValueError, TypeError, InvalidSignature) as exc:
                raise WitnessCheckpointError("checkpoint authority signature invalid") from exc
            previous_digest = digest
            previous_registry_generation = checkpoint["registry_generation"]
            head = checkpoint
        if previous_registry_generation < minimum_generation:
            raise WitnessCheckpointError("checkpoint chain is below required minimum generation")
        return {
            "valid": True, "errors": [], "registry_id": registry_id,
            "checkpoint_generation": len(checkpoints),
            "registry_generation": previous_registry_generation,
            "head_checkpoint_sha256": previous_digest,
            "head_registry_sha256": head["registry_sha256"],
            "authority_identity_authenticated": False,
            "trusted_time_established": False,
            "external_transparency_log_verified": False,
        }
    except (WitnessCheckpointError, TypeError, ValueError, KeyError) as exc:
        return {
            "valid": False, "errors": [str(exc)],
            "authority_identity_authenticated": False,
            "trusted_time_established": False,
            "external_transparency_log_verified": False,
        }


def verify_evidence_with_checkpoint_chain(
    *,
    bundle: Mapping[str, Any],
    registry: Mapping[str, Any],
    checkpoints: Sequence[Mapping[str, Any]],
    authority_public_key: Ed25519PublicKey,
    minimum_generation: int = 1,
) -> dict[str, Any]:
    """Verify evidence only against the registry committed by a valid chain head."""
    chain = verify_registry_checkpoint_chain(
        checkpoints=checkpoints,
        authority_public_key=authority_public_key,
        minimum_generation=minimum_generation,
    )
    if not chain["valid"]:
        return {"valid": False, "errors": chain["errors"],
                "checkpoint_chain_valid": False,
                "external_transparency_log_verified": False}
    registry_result = verify_signed_witness_registry(
        registry=registry, authority_public_key=authority_public_key,
        minimum_generation=chain["registry_generation"],
    )
    if not registry_result["valid"]:
        return {"valid": False, "errors": registry_result["errors"],
                "checkpoint_chain_valid": True,
                "external_transparency_log_verified": False}
    if (registry_result["generation"] != chain["registry_generation"]
            or registry_result["registry_sha256"] != chain["head_registry_sha256"]):
        return {"valid": False, "errors": ["registry does not match checkpoint-chain head"],
                "checkpoint_chain_valid": True,
                "external_transparency_log_verified": False}
    result = verify_evidence_with_witness_registry(
        bundle=bundle, registry=registry, authority_public_key=authority_public_key,
        minimum_generation=chain["registry_generation"],
    )
    return {
        **result,
        "checkpoint_chain_valid": True,
        "checkpoint_generation": chain["checkpoint_generation"],
        "head_checkpoint_sha256": chain["head_checkpoint_sha256"],
        "external_transparency_log_verified": False,
        "trusted_time_established": False,
        "authority_identity_authenticated": False,
    }
