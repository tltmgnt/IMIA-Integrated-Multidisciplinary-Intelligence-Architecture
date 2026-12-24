"""Cryptographically authenticated independent-verifier receipts.

A valid signature proves that a trusted key signed a bounded verification
record. It does not prove the signer's independence or mathematical truth;
key enrollment and identity review remain external governance decisions.
"""
from __future__ import annotations

import base64
import json
from collections.abc import Mapping
from typing import Any

from .domain_model import validate_independent_verification


def canonical_receipt_payload(record: Mapping[str, Any]) -> bytes:
    """Canonical bytes covered by an Ed25519 receipt signature."""
    payload = {key: value for key, value in record.items() if key != "signature"}
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sign_verification_receipt(
    record: Mapping[str, Any],
    *,
    private_key_raw: bytes,
    verifier_key_id: str,
    verifier_identity: str,
    candidate_author_identity: str,
) -> dict[str, Any]:
    """Sign a completed record using a verifier-held raw Ed25519 private key.

    Private keys must remain with the independent verifier and must never be
    committed to the repository or included in a dossier.
    """
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    except ImportError as exc:
        raise RuntimeError("cryptography is required for signed verifier receipts") from exc
    if not verifier_key_id.strip() or not verifier_identity.strip():
        raise ValueError("verifier key ID and identity are required")
    if not candidate_author_identity.strip() or candidate_author_identity == verifier_identity:
        raise ValueError("candidate author and verifier identities must be distinct")
    signed = dict(record)
    signed.update({
        "verifier_key_id": verifier_key_id,
        "verifier_identity": verifier_identity,
        "candidate_author_identity": candidate_author_identity,
    })
    signed.pop("signature", None)
    private_key = Ed25519PrivateKey.from_private_bytes(private_key_raw)
    signed["signature"] = base64.b64encode(
        private_key.sign(canonical_receipt_payload(signed))
    ).decode("ascii")
    return signed


def validate_signed_independent_verification(
    record: dict[str, Any],
    trusted_verifier_keys: Mapping[str, Mapping[str, str]],
) -> dict[str, Any]:
    """Validate structure and verify a signature against an external trust map.

    The trust map must be supplied by a trusted governance source; keys in the
    record itself are never trusted. No default or embedded key is accepted.
    """
    structural = validate_independent_verification(record)
    errors = list(structural.get("errors", []))
    key_id = record.get("verifier_key_id")
    signature_text = record.get("signature")
    verifier_identity = record.get("verifier_identity")
    candidate_identity = record.get("candidate_author_identity")
    trust_entry = trusted_verifier_keys.get(key_id) if isinstance(key_id, str) else None
    if not isinstance(trust_entry, Mapping):
        errors.append("verifier_key_id is not present in the external trusted-key registry")
    else:
        if trust_entry.get("verifier_identity") != verifier_identity:
            errors.append("verifier identity does not match the trusted-key registry")
        public_key_text = trust_entry.get("public_key_b64")
        if not isinstance(public_key_text, str):
            errors.append("trusted registry entry must contain public_key_b64")
        elif not isinstance(signature_text, str):
            errors.append("signature is required")
        else:
            try:
                from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
                public_key = Ed25519PublicKey.from_public_bytes(
                    base64.b64decode(public_key_text, validate=True)
                )
                signature = base64.b64decode(signature_text, validate=True)
                public_key.verify(signature, canonical_receipt_payload(record))
            except ImportError:
                errors.append("cryptography is required to verify signed receipts")
            except Exception:
                errors.append("receipt signature is invalid")
    if not isinstance(candidate_identity, str) or not candidate_identity.strip():
        errors.append("candidate_author_identity is required")
    if not isinstance(verifier_identity, str) or not verifier_identity.strip():
        errors.append("verifier_identity is required")
    if candidate_identity == verifier_identity:
        errors.append("candidate author and verifier identities must differ")
    valid = not errors
    return {
        "valid": valid,
        "classification": "SIGNED_INDEPENDENT_REPRODUCTION_CANDIDATE" if valid else "NOT_AUTHENTICATED",
        "errors": errors,
        "signature_verified": valid,
        "claim_promotion": False,
        "requires_external_independence_review": True,
    }
