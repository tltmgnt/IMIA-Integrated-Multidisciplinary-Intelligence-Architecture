"""Externally authenticated trust-root checkpoints and anti-rollback checks.

Signing keys and monotonic anchor storage are deliberately injected by the
deployment. This module does not create, persist, or authenticate either trust
service itself.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Callable, Protocol


class TrustRootCheckpointError(RuntimeError):
    """Base exception for checkpoint validation failures."""


class TrustRootCheckpointSignatureError(TrustRootCheckpointError):
    """Raised when a checkpoint signature is missing or invalid."""


class TrustRootCheckpointRollbackError(TrustRootCheckpointError):
    """Raised when a checkpoint is older than or conflicts with its anchor."""


class TrustRootCheckpointAnchorConflict(TrustRootCheckpointError):
    """Raised when the external anchor changes during a compare-and-set."""


class MonotonicTrustRootAnchor(Protocol):
    """Externally durable, independently administered monotonic anchor."""

    def load(self, store_id: str) -> dict[str, Any] | None:
        """Return the current anchor or None when no checkpoint is enrolled."""

    def compare_and_set(
        self,
        store_id: str,
        expected: dict[str, Any] | None,
        replacement: dict[str, Any],
    ) -> bool:
        """Atomically replace expected with replacement; return False on conflict."""


Signer = Callable[[bytes], bytes]
SignatureVerifier = Callable[[str, bytes, bytes], bool]


def canonical_checkpoint_bytes(snapshot: dict[str, Any], signer_id: str) -> bytes:
    """Canonical bytes to be signed; signer identity is included in the envelope."""
    if not isinstance(snapshot, dict):
        raise TypeError("snapshot must be an object")
    if not isinstance(signer_id, str) or not signer_id.strip():
        raise ValueError("signer_id is required")
    envelope = {
        "schema": "imia.trust-root-checkpoint-envelope.v1",
        "signer_id": signer_id,
        "snapshot": snapshot,
    }
    try:
        return json.dumps(
            envelope, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("checkpoint must contain finite canonical JSON") from exc


def sign_trust_root_snapshot(
    snapshot: dict[str, Any], signer_id: str, signer: Signer,
) -> dict[str, Any]:
    """Produce a detached signature using a caller-managed signing service."""
    if not callable(signer):
        raise TypeError("signer must be callable")
    payload = canonical_checkpoint_bytes(snapshot, signer_id)
    signature = signer(payload)
    if not isinstance(signature, bytes) or not signature:
        raise TrustRootCheckpointSignatureError(
            "signing service must return non-empty signature bytes"
        )
    return {
        "schema": "imia.trust-root-checkpoint-signature.v1",
        "signer_id": signer_id,
        "signature_hex": signature.hex(),
        "payload_sha256": hashlib.sha256(payload).hexdigest(),
    }


def verify_and_anchor_trust_root_snapshot(
    snapshot: dict[str, Any],
    signed_checkpoint: dict[str, Any],
    verifier: SignatureVerifier,
    anchor: MonotonicTrustRootAnchor,
) -> dict[str, Any]:
    """Authenticate a snapshot and monotonically advance an external anchor.

    The verifier must validate signer_id against independently provisioned
    publisher trust. The anchor must be durable and administered outside the
    SQLite trust-root database. This function fails closed on either boundary.
    """
    if not isinstance(snapshot, dict):
        raise TypeError("snapshot must be an object")
    if not isinstance(signed_checkpoint, dict):
        raise TypeError("signed_checkpoint must be an object")
    if not callable(verifier):
        raise TypeError("verifier must be callable")
    if anchor is None or not callable(getattr(anchor, "load", None)) or not callable(
        getattr(anchor, "compare_and_set", None)
    ):
        raise TypeError("an external monotonic anchor is required")

    if snapshot.get("schema") != "imia.durable-trust-root-snapshot.v1":
        raise TrustRootCheckpointError("unsupported trust-root snapshot schema")
    store_id = snapshot.get("store_id")
    count = snapshot.get("event_count")
    head = snapshot.get("head_digest")
    if not isinstance(store_id, str) or not store_id.strip():
        raise TrustRootCheckpointError("snapshot store_id is required")
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise TrustRootCheckpointError(
            "snapshot event_count must be a non-negative integer"
        )
    if not isinstance(head, str) or re.fullmatch(r"[0-9a-f]{64}", head) is None:
        raise TrustRootCheckpointError("snapshot head_digest must be lowercase SHA-256")

    if signed_checkpoint.get("schema") != "imia.trust-root-checkpoint-signature.v1":
        raise TrustRootCheckpointSignatureError(
            "unsupported checkpoint signature schema"
        )
    signer_id = signed_checkpoint.get("signer_id")
    signature_hex = signed_checkpoint.get("signature_hex")
    payload_digest = signed_checkpoint.get("payload_sha256")
    if not isinstance(signer_id, str) or not signer_id.strip():
        raise TrustRootCheckpointSignatureError("checkpoint signer_id is required")
    valid_hex = (
        isinstance(signature_hex, str)
        and re.fullmatch(r"(?:[0-9a-f]{2})+", signature_hex) is not None
    )
    if not valid_hex:
        raise TrustRootCheckpointSignatureError(
            "checkpoint signature encoding is invalid"
        )

    payload = canonical_checkpoint_bytes(snapshot, signer_id)
    actual_payload_digest = hashlib.sha256(payload).hexdigest()
    if payload_digest != actual_payload_digest:
        raise TrustRootCheckpointSignatureError(
            "checkpoint payload digest does not match"
        )
    try:
        valid_signature = verifier(signer_id, payload, bytes.fromhex(signature_hex))
    except Exception as exc:
        raise TrustRootCheckpointSignatureError(
            f"signature verifier failed: {type(exc).__name__}"
        ) from exc
    if valid_signature is not True:
        raise TrustRootCheckpointSignatureError("checkpoint signature is invalid")

    replacement = {
        "schema": "imia.trust-root-monotonic-anchor.v1",
        "store_id": store_id,
        "event_count": count,
        "head_digest": head,
        "signer_id": signer_id,
        "payload_sha256": actual_payload_digest,
    }
    current = anchor.load(store_id)
    if current is not None:
        if not isinstance(current, dict) or current.get("store_id") != store_id:
            raise TrustRootCheckpointError("external anchor record is malformed")
        old_count = current.get("event_count")
        old_head = current.get("head_digest")
        if (
            isinstance(old_count, bool)
            or not isinstance(old_count, int)
            or old_count < 0
        ):
            raise TrustRootCheckpointError("external anchor event_count is malformed")
        if (
            not isinstance(old_head, str)
            or re.fullmatch(r"[0-9a-f]{64}", old_head) is None
        ):
            raise TrustRootCheckpointError("external anchor head_digest is malformed")
        if count < old_count:
            raise TrustRootCheckpointRollbackError(
                "checkpoint is older than external anchor"
            )
        if count == old_count:
            if head != old_head:
                raise TrustRootCheckpointRollbackError(
                    "checkpoint conflicts with external anchor at the same sequence"
                )
            return {
                "accepted": True,
                "anchor_advanced": False,
                "event_count": count,
                "head_digest": head,
                "signer_id": signer_id,
                "publisher_authenticated": True,
                "rollback_protected_by_external_anchor": True,
            }

    if not anchor.compare_and_set(store_id, current, replacement):
        raise TrustRootCheckpointAnchorConflict(
            "external anchor changed concurrently; reload and re-verify checkpoint"
        )
    return {
        "accepted": True,
        "anchor_advanced": True,
        "event_count": count,
        "head_digest": head,
        "signer_id": signer_id,
        "publisher_authenticated": True,
        "rollback_protected_by_external_anchor": True,
    }
