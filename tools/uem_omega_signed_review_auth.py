"""Fail-closed Ed25519 authorization for UEM-Ω semantic review records.

A valid signature proves possession of an enrolled private key and integrity of
this review payload. It does not establish real-world identity, expertise,
independence, or correctness of the review.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from uem_omega_semantic_review import SemanticReview, verify_review_digest

DOMAIN = b"IMIA-UEM-OMEGA-SEMANTIC-REVIEW-V1\0"
HEX_64 = re.compile(r"[0-9a-f]{64}\Z")
HEX_128 = re.compile(r"[0-9a-f]{128}\Z")


class ReviewerAuthorizationError(ValueError):
    """Raised when a signed review cannot be authenticated."""


def signed_review_payload(review: SemanticReview) -> bytes:
    """Return domain-separated deterministic bytes for the complete review record."""
    if not isinstance(review, SemanticReview) or not verify_review_digest(review):
        raise ReviewerAuthorizationError("review must be a valid, untampered semantic review")
    canonical = json.dumps(
        review.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    return DOMAIN + canonical


def verify_signed_review(
    review: SemanticReview,
    *,
    key_id: str,
    signature_hex: str,
    registry_path: str | Path,
) -> bool:
    """Verify an Ed25519 signature against the fail-closed trusted reviewer registry."""
    if not isinstance(review, SemanticReview) or not verify_review_digest(review):
        raise ReviewerAuthorizationError("review must be a valid, untampered semantic review")

    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError as exc:
        raise ReviewerAuthorizationError(
            "Ed25519 verification requires the optional cryptography dependency"
        ) from exc

    if not isinstance(key_id, str) or not HEX_64.fullmatch(key_id):
        raise ReviewerAuthorizationError("key_id must be 64 lowercase hexadecimal characters")
    if not isinstance(signature_hex, str) or not HEX_128.fullmatch(signature_hex):
        raise ReviewerAuthorizationError("signature_hex must be 128 lowercase hexadecimal characters")

    try:
        registry = json.loads(Path(registry_path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ReviewerAuthorizationError("trusted reviewer registry is unavailable or malformed") from exc

    if not isinstance(registry, dict) or registry.get("schema") != "imia.trusted_reviewer_keys.v1":
        raise ReviewerAuthorizationError("unsupported trusted reviewer registry schema")
    entries = registry.get("keys")
    if not isinstance(entries, list):
        raise ReviewerAuthorizationError("trusted reviewer registry keys must be a list")

    matches = [entry for entry in entries if isinstance(entry, dict) and entry.get("key_id") == key_id]
    if len(matches) != 1:
        raise ReviewerAuthorizationError("reviewer key is unknown or duplicated")
    entry: dict[str, Any] = matches[0]
    if entry.get("status") != "ACTIVE":
        raise ReviewerAuthorizationError("reviewer key is not ACTIVE")
    name = entry.get("reviewer_full_name")
    if not isinstance(name, str) or not name.strip() or review.reviewer_id != name:
        raise ReviewerAuthorizationError("reviewer identity does not match the enrolled key")

    public_hex = entry.get("public_key_hex")
    if not isinstance(public_hex, str) or not re.fullmatch(r"[0-9a-f]{64}", public_hex):
        raise ReviewerAuthorizationError("enrolled public key is malformed")
    public_bytes = bytes.fromhex(public_hex)
    if hashlib.sha256(public_bytes).hexdigest() != key_id:
        raise ReviewerAuthorizationError("reviewer key fingerprint mismatch")

    try:
        Ed25519PublicKey.from_public_bytes(public_bytes).verify(
            bytes.fromhex(signature_hex), signed_review_payload(review)
        )
    except (InvalidSignature, ValueError) as exc:
        raise ReviewerAuthorizationError("Ed25519 review signature verification failed") from exc
    return True
