"""Signed checkpoints and read-only crash-recovery assessment for ALR."""
from __future__ import annotations

import base64
import re
from collections.abc import Mapping
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from imia.alr_assurance_contract import (
    ALRAssuranceContractError,
    canonical_bytes,
    canonical_digest,
    require_digest,
    require_nonempty,
)
from imia.research_event_store import ResearchEventStore

_COMMIT_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_SCHEMA = "imia.alr-audit-checkpoint.v1"
_EXPECTED_FIELDS = {
    "schema", "session_id", "event_count", "head_digest", "repository_commit",
    "anchor_id", "sqlite_quick_check", "checkpoint_digest", "anchor_signature_base64",
}


class ALRRecoveryError(ValueError):
    """Invalid checkpoint or unsafe recovery comparison."""


def create_audit_checkpoint(
    *, store: ResearchEventStore, session_id: str, repository_commit: str,
    anchor_id: str, anchor_private_key: Ed25519PrivateKey,
) -> dict[str, Any]:
    """Sign a verified session head for independent external retention."""
    try:
        require_nonempty(session_id, "session_id")
        require_nonempty(repository_commit, "repository_commit")
        require_nonempty(anchor_id, "anchor_id")
    except ALRAssuranceContractError as exc:
        raise ALRRecoveryError(str(exc)) from exc
    if not _COMMIT_RE.fullmatch(repository_commit):
        raise ALRRecoveryError("repository_commit must be a lowercase 40- or 64-character Git SHA")
    if not isinstance(anchor_private_key, Ed25519PrivateKey):
        raise ALRRecoveryError("anchor_private_key must be Ed25519")

    verified = store.verify(session_id)
    if verified.get("sqlite_quick_check") != "ok":
        raise ALRRecoveryError("SQLite integrity check did not return ok")
    body = {
        "schema": _SCHEMA,
        "session_id": session_id,
        "event_count": verified["event_count"],
        "head_digest": verified["head_digest"],
        "repository_commit": repository_commit,
        "anchor_id": anchor_id,
        "sqlite_quick_check": "ok",
    }
    digest = canonical_digest(body)
    signed = {**body, "checkpoint_digest": digest}
    signature = anchor_private_key.sign(canonical_bytes(signed))
    return {
        **signed,
        "anchor_signature_base64": base64.b64encode(signature).decode("ascii"),
    }


def verify_audit_checkpoint(
    *, checkpoint: Mapping[str, Any], anchor_public_key: Ed25519PublicKey,
) -> dict[str, Any]:
    """Verify exact checkpoint schema, digest, field types and Ed25519 signature."""
    if not isinstance(checkpoint, Mapping) or set(checkpoint) != _EXPECTED_FIELDS:
        raise ALRRecoveryError("checkpoint fields are missing or unexpected")
    if checkpoint["schema"] != _SCHEMA:
        raise ALRRecoveryError("unsupported checkpoint schema")
    if not isinstance(anchor_public_key, Ed25519PublicKey):
        raise ALRRecoveryError("anchor_public_key must be Ed25519")
    try:
        require_nonempty(checkpoint["session_id"], "session_id")
        require_nonempty(checkpoint["repository_commit"], "repository_commit")
        require_nonempty(checkpoint["anchor_id"], "anchor_id")
        require_digest(checkpoint["head_digest"], "head_digest")
        require_digest(checkpoint["checkpoint_digest"], "checkpoint_digest")
    except ALRAssuranceContractError as exc:
        raise ALRRecoveryError(str(exc)) from exc

    if not _COMMIT_RE.fullmatch(checkpoint["repository_commit"]):
        raise ALRRecoveryError("repository_commit must be a lowercase 40- or 64-character Git SHA")
    if type(checkpoint["event_count"]) is not int or checkpoint["event_count"] < 0:
        raise ALRRecoveryError("event_count must be a non-negative integer")
    if checkpoint["sqlite_quick_check"] != "ok":
        raise ALRRecoveryError("checkpoint SQLite integrity result is not ok")
    encoded_signature = checkpoint["anchor_signature_base64"]
    if not isinstance(encoded_signature, str):
        raise ALRRecoveryError("anchor_signature_base64 must be a string")

    body = {
        key: checkpoint[key]
        for key in _EXPECTED_FIELDS
        if key not in {"checkpoint_digest", "anchor_signature_base64"}
    }
    if canonical_digest(body) != checkpoint["checkpoint_digest"]:
        raise ALRRecoveryError("checkpoint digest mismatch")
    try:
        signature = base64.b64decode(encoded_signature, validate=True)
        if len(signature) != 64:
            raise ALRRecoveryError("Ed25519 signature must contain exactly 64 bytes")
        anchor_public_key.verify(
            signature,
            canonical_bytes({**body, "checkpoint_digest": checkpoint["checkpoint_digest"]}),
        )
    except (ValueError, TypeError, InvalidSignature) as exc:
        raise ALRRecoveryError("checkpoint anchor signature is invalid") from exc

    return {
        "valid": True,
        "checkpoint_digest": checkpoint["checkpoint_digest"],
        "session_id": checkpoint["session_id"],
        "event_count": checkpoint["event_count"],
        "head_digest": checkpoint["head_digest"],
        "anchor_id": checkpoint["anchor_id"],
        "repository_commit": checkpoint["repository_commit"],
    }


def assess_crash_recovery(
    *, store: ResearchEventStore, checkpoint: Mapping[str, Any],
    anchor_public_key: Ed25519PublicKey,
) -> dict[str, Any]:
    """Compare local chain with the exact anchored prefix; never mutate storage."""
    anchored = verify_audit_checkpoint(
        checkpoint=checkpoint, anchor_public_key=anchor_public_key
    )
    local = store.verify(anchored["session_id"])
    local_events = store.read_events(anchored["session_id"])

    # Fail closed if the store changed between integrity verification and prefix read.
    local_head = local_events[-1]["event_digest"] if local_events else "0" * 64
    if len(local_events) != local["event_count"] or local_head != local["head_digest"]:
        raise ALRRecoveryError("local event history changed during recovery assessment")

    anchor_count = anchored["event_count"]
    local_count = len(local_events)
    if local_count < anchor_count:
        status = "LOCAL_BEHIND_ANCHOR"
    elif anchor_count == 0:
        status = "MATCH" if local_count == 0 else "LOCAL_AHEAD_OF_ANCHOR"
    else:
        anchored_prefix_head = local_events[anchor_count - 1]["event_digest"]
        if anchored_prefix_head != anchored["head_digest"]:
            status = "DIVERGED_AT_OR_BEFORE_ANCHOR"
        elif local_count == anchor_count:
            status = "MATCH"
        else:
            status = "LOCAL_AHEAD_OF_ANCHOR"

    return {
        "status": status,
        "session_id": anchored["session_id"],
        "anchored_event_count": anchor_count,
        "local_event_count": local_count,
        "anchored_head_digest": anchored["head_digest"],
        "local_head_digest": local_head,
        "recovery_action": "NONE_REQUIRED" if status == "MATCH" else "QUARANTINE_READ_ONLY",
        "storage_mutated": False,
        "scientific_truth_established": False,
    }
