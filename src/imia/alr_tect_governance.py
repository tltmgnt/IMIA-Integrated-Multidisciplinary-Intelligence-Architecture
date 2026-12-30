"""Audit bridge for already-authorized TECT-X claim transitions.

This adapter records an approval-bound receipt; it is not a TECT-X authority.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from imia.alr_assurance_contract import canonical_digest, require_digest, require_nonempty
from imia.research_event_store import (
    ResearchEventIntegrityError,
    ResearchEventStore,
    event_digest,
)


class ALRTECTGovernanceError(ValueError):
    """Invalid, unauthenticated, or conflicting TECT-X governance receipt."""


_ALLOWED_STATES = {
    "PROPOSED", "UNDER_REVIEW", "SUPPORTED", "REPRODUCED",
    "REJECTED", "INCONCLUSIVE", "FURTHER_TESTING",
}
_COMMIT_SHA = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")


def _receipt_for_transition(
    history: list[dict[str, Any]],
    *,
    transition_id: str,
    transition_digest: str,
    approval_digest: str,
    reviewer_id: str,
) -> dict[str, Any] | None:
    matches = [
        prior for prior in history
        if prior.get("payload", {}).get("transition_id") == transition_id
    ]
    if not matches:
        return None
    if len(matches) != 1:
        raise ALRTECTGovernanceError("duplicate receipts exist for one transition ID")
    prior = matches[0]
    payload = prior["payload"]
    if (
        payload.get("transition_digest") != transition_digest
        or payload.get("approval_digest") != approval_digest
        or payload.get("reviewer_id") != reviewer_id
    ):
        raise ALRTECTGovernanceError("transition ID collision or receipt binding changed")
    return {
        "status": "ALREADY_RECORDED",
        "event_digest": prior["event_digest"],
        "transition_digest": transition_digest,
        "evidence_promotion": "NOT_PERFORMED_BY_ALR",
    }


def record_tect_transition_receipt(
    *,
    store: ResearchEventStore,
    session_id: str,
    transition: Mapping[str, Any],
    approval: Mapping[str, Any],
    reviewer_id: str,
) -> dict[str, Any]:
    """Persist a receipt for a transition already authorized by upstream TECT-X.

    The upstream lifecycle and approval service remain authoritative. This
    function checks shape and digest bindings, rejects self-approval, and writes
    an append-only receipt. It does not authenticate identities or promote claims.
    """
    require_nonempty(session_id, "session_id")
    require_nonempty(reviewer_id, "reviewer_id")
    if not isinstance(transition, Mapping) or not isinstance(approval, Mapping):
        raise ALRTECTGovernanceError("transition and approval must be mappings")

    required_transition = {
        "transition_id", "claim_id", "from_state", "to_state",
        "tect_event_digest", "registry_state_digest", "commit_sha",
    }
    if set(transition) != required_transition:
        raise ALRTECTGovernanceError("transition fields are missing or unexpected")
    for field in ("transition_id", "claim_id", "commit_sha"):
        require_nonempty(transition[field], field)
    if not _COMMIT_SHA.fullmatch(transition["commit_sha"]):
        raise ALRTECTGovernanceError("commit_sha must be a 40- or 64-character lowercase Git SHA")
    for field in ("tect_event_digest", "registry_state_digest"):
        require_digest(transition[field], field)
    for field in ("from_state", "to_state"):
        if not isinstance(transition[field], str) or transition[field] not in _ALLOWED_STATES:
            raise ALRTECTGovernanceError(f"{field} is not a recognized TECT-X state")
    if transition["from_state"] == transition["to_state"]:
        raise ALRTECTGovernanceError("no-op state transition is not auditable")

    expected_approval = {
        "approval_id", "transition_digest", "approver_id", "decision", "rationale_digest",
    }
    if set(approval) != expected_approval:
        raise ALRTECTGovernanceError("approval fields are missing or unexpected")
    for field in ("approval_id", "approver_id"):
        require_nonempty(approval[field], field)
    require_digest(approval["transition_digest"], "transition_digest")
    require_digest(approval["rationale_digest"], "rationale_digest")
    if approval["decision"] != "APPROVED":
        raise ALRTECTGovernanceError("TECT-X transition lacks explicit approval")
    if approval["approver_id"] == reviewer_id:
        raise ALRTECTGovernanceError("requester/reviewer self-approval is prohibited")

    try:
        transition_digest = canonical_digest(dict(transition))
        approval_digest = canonical_digest(dict(approval))
    except (TypeError, ValueError) as exc:
        raise ALRTECTGovernanceError("transition or approval is not canonical finite JSON") from exc
    if approval["transition_digest"] != transition_digest:
        raise ALRTECTGovernanceError("approval does not bind the exact transition")

    history = store.read_events(session_id)
    existing = _receipt_for_transition(
        history,
        transition_id=transition["transition_id"],
        transition_digest=transition_digest,
        approval_digest=approval_digest,
        reviewer_id=reviewer_id,
    )
    if existing is not None:
        return existing

    payload = {
        "schema": "imia.alr-tect-governance-receipt.v1",
        "transition_id": transition["transition_id"],
        "transition_digest": transition_digest,
        "claim_id": transition["claim_id"],
        "from_state": transition["from_state"],
        "to_state": transition["to_state"],
        "tect_event_digest": transition["tect_event_digest"],
        "registry_state_digest": transition["registry_state_digest"],
        "commit_sha": transition["commit_sha"],
        "approval_id": approval["approval_id"],
        "approval_digest": approval_digest,
        "approver_id": approval["approver_id"],
        "reviewer_id": reviewer_id,
        "governance_authority": "TECT_X_UPSTREAM",
        "evidence_promotion": "NOT_PERFORMED_BY_ALR",
        "scientific_truth_established": False,
    }
    event = {
        "sequence": len(history),
        "event_type": "ALR_TECT_TRANSITION_RECEIPT",
        "payload": payload,
        "previous_digest": history[-1]["event_digest"] if history else "0" * 64,
    }
    event["event_digest"] = event_digest(event)
    try:
        store.append_event(session_id, event)
    except ResearchEventIntegrityError:
        # A concurrent writer may have appended the same transition after our
        # read. Re-read the verified chain; only an exact receipt is idempotent.
        refreshed = store.read_events(session_id)
        existing = _receipt_for_transition(
            refreshed,
            transition_id=transition["transition_id"],
            transition_digest=transition_digest,
            approval_digest=approval_digest,
            reviewer_id=reviewer_id,
        )
        if existing is not None:
            return existing
        raise

    store.verify(session_id)
    return {
        "status": "RECORDED",
        "event_digest": event["event_digest"],
        "transition_digest": transition_digest,
        "evidence_promotion": "NOT_PERFORMED_BY_ALR",
    }
