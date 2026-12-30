"""Signed checkpoints and read-only crash-recovery assessment for ALR."""
from __future__ import annotations
import base64
from collections.abc import Mapping
from typing import Any
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from imia.alr_assurance_contract import canonical_bytes, canonical_digest, require_digest, require_nonempty
from imia.research_event_store import ResearchEventStore

class ALRRecoveryError(ValueError):
    """Invalid checkpoint or recovery comparison."""

def create_audit_checkpoint(*, store: ResearchEventStore, session_id: str,
                            repository_commit: str, anchor_id: str,
                            anchor_private_key: Ed25519PrivateKey) -> dict[str, Any]:
    """Sign a verified session head for independent external retention."""
    require_nonempty(session_id, "session_id")
    require_nonempty(repository_commit, "repository_commit")
    require_nonempty(anchor_id, "anchor_id")
    if not isinstance(anchor_private_key, Ed25519PrivateKey):
        raise ALRRecoveryError("anchor_private_key must be Ed25519")
    verified = store.verify(session_id)
    body = {"schema": "imia.alr-audit-checkpoint.v1", "session_id": session_id,
            "event_count": verified["event_count"], "head_digest": verified["head_digest"],
            "repository_commit": repository_commit, "anchor_id": anchor_id,
            "sqlite_quick_check": verified["sqlite_quick_check"]}
    digest = canonical_digest(body)
    signed = {**body, "checkpoint_digest": digest}
    signature = anchor_private_key.sign(canonical_bytes(signed))
    return {**signed, "anchor_signature_base64": base64.b64encode(signature).decode("ascii")}

def verify_audit_checkpoint(*, checkpoint: Mapping[str, Any],
                            anchor_public_key: Ed25519PublicKey) -> dict[str, Any]:
    """Verify exact checkpoint schema, digest and Ed25519 signature."""
    expected = {"schema", "session_id", "event_count", "head_digest", "repository_commit",
                "anchor_id", "sqlite_quick_check", "checkpoint_digest", "anchor_signature_base64"}
    if not isinstance(checkpoint, Mapping) or set(checkpoint) != expected:
        raise ALRRecoveryError("checkpoint fields are missing or unexpected")
    if checkpoint["schema"] != "imia.alr-audit-checkpoint.v1":
        raise ALRRecoveryError("unsupported checkpoint schema")
    require_nonempty(checkpoint["session_id"], "session_id")
    require_nonempty(checkpoint["repository_commit"], "repository_commit")
    require_nonempty(checkpoint["anchor_id"], "anchor_id")
    if type(checkpoint["event_count"]) is not int or checkpoint["event_count"] < 0:
        raise ALRRecoveryError("event_count must be a non-negative integer")
    require_digest(checkpoint["head_digest"], "head_digest")
    require_digest(checkpoint["checkpoint_digest"], "checkpoint_digest")
    body = {key: checkpoint[key] for key in expected
            if key not in {"checkpoint_digest", "anchor_signature_base64"}}
    if canonical_digest(body) != checkpoint["checkpoint_digest"]:
        raise ALRRecoveryError("checkpoint digest mismatch")
    try:
        signature = base64.b64decode(checkpoint["anchor_signature_base64"], validate=True)
        if not isinstance(anchor_public_key, Ed25519PublicKey):
            raise ALRRecoveryError("anchor_public_key must be Ed25519")
        anchor_public_key.verify(signature, canonical_bytes(
            {**body, "checkpoint_digest": checkpoint["checkpoint_digest"]}))
    except (ValueError, TypeError, InvalidSignature) as exc:
        raise ALRRecoveryError("checkpoint anchor signature is invalid") from exc
    return {"valid": True, "checkpoint_digest": checkpoint["checkpoint_digest"],
            "session_id": checkpoint["session_id"], "event_count": checkpoint["event_count"],
            "head_digest": checkpoint["head_digest"]}

def assess_crash_recovery(*, store: ResearchEventStore, checkpoint: Mapping[str, Any],
                          anchor_public_key: Ed25519PublicKey) -> dict[str, Any]:
    """Compare local chain with external checkpoint; never mutate storage."""
    anchored = verify_audit_checkpoint(checkpoint=checkpoint, anchor_public_key=anchor_public_key)
    local = store.verify(anchored["session_id"])
    if local["event_count"] == anchored["event_count"] and local["head_digest"] == anchored["head_digest"]:
        status = "MATCH"
    elif local["event_count"] > anchored["event_count"]:
        status = "LOCAL_AHEAD_OF_ANCHOR"
    elif local["event_count"] < anchored["event_count"]:
        status = "LOCAL_BEHIND_ANCHOR"
    else:
        status = "DIVERGED_AT_EQUAL_LENGTH"
    return {"status": status, "session_id": anchored["session_id"],
            "anchored_event_count": anchored["event_count"], "local_event_count": local["event_count"],
            "anchored_head_digest": anchored["head_digest"], "local_head_digest": local["head_digest"],
            "recovery_action": "NONE_REQUIRED" if status == "MATCH" else "QUARANTINE_READ_ONLY",
            "storage_mutated": False, "scientific_truth_established": False}
