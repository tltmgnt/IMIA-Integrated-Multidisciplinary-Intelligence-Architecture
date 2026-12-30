"""Audit bridge for already-authorized TECT-X claim transitions.

This adapter does not make governance decisions. It records a transition only
after the caller supplies the durable TECT-X event and its approval bindings.
"""
from __future__ import annotations
from collections.abc import Mapping
from typing import Any
from imia.alr_assurance_contract import canonical_digest, require_digest, require_nonempty
from imia.research_event_store import ResearchEventStore, event_digest

class ALRTECTGovernanceError(ValueError):
    """Invalid or conflicting TECT-X governance receipt."""

_ALLOWED_STATES = {"PROPOSED", "UNDER_REVIEW", "SUPPORTED", "REPRODUCED",
                   "REJECTED", "INCONCLUSIVE", "FURTHER_TESTING"}

def record_tect_transition_receipt(*, store: ResearchEventStore, session_id: str,
                                   transition: Mapping[str, Any],
                                   approval: Mapping[str, Any],
                                   reviewer_id: str) -> dict[str, Any]:
    """Persist a provenance-bound receipt for a transition already accepted by TECT-X.

    The upstream TECT-X lifecycle remains the decision authority. This function
    rejects missing approvals and never changes claim state or promotes evidence.
    """
    require_nonempty(session_id, "session_id")
    require_nonempty(reviewer_id, "reviewer_id")
    if not isinstance(transition, Mapping) or not isinstance(approval, Mapping):
        raise ALRTECTGovernanceError("transition and approval must be mappings")
    required_transition = {"transition_id", "claim_id", "from_state", "to_state",
                           "tect_event_digest", "registry_state_digest", "commit_sha"}
    if set(transition) != required_transition:
        raise ALRTECTGovernanceError("transition fields are missing or unexpected")
    for field in ("transition_id", "claim_id", "commit_sha"):
        require_nonempty(transition[field], field)
    for field in ("tect_event_digest", "registry_state_digest"):
        require_digest(transition[field], field)
    if transition["from_state"] not in _ALLOWED_STATES or transition["to_state"] not in _ALLOWED_STATES:
        raise ALRTECTGovernanceError("unknown TECT-X state")
    if transition["from_state"] == transition["to_state"]:
        raise ALRTECTGovernanceError("no-op state transition is not auditable")
    expected_approval = {"approval_id", "transition_digest", "approver_id",
                         "decision", "rationale_digest"}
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
    if approval["transition_digest"] != canonical_digest(dict(transition)):
        raise ALRTECTGovernanceError("approval does not bind the exact transition")
    history = store.read_events(session_id)
    for prior in history:
        payload = prior.get("payload", {})
        if payload.get("transition_id") == transition["transition_id"]:
            if payload.get("transition_digest") == canonical_digest(dict(transition)):
                return {"status": "ALREADY_RECORDED", "event_digest": prior["event_digest"]}
            raise ALRTECTGovernanceError("transition ID collision")
    payload = {
        "schema": "imia.alr-tect-governance-receipt.v1",
        "transition_id": transition["transition_id"],
        "transition_digest": canonical_digest(dict(transition)),
        "claim_id": transition["claim_id"],
        "from_state": transition["from_state"],
        "to_state": transition["to_state"],
        "tect_event_digest": transition["tect_event_digest"],
        "registry_state_digest": transition["registry_state_digest"],
        "commit_sha": transition["commit_sha"],
        "approval_id": approval["approval_id"],
        "approval_digest": canonical_digest(dict(approval)),
        "approver_id": approval["approver_id"],
        "reviewer_id": reviewer_id,
        "governance_authority": "TECT_X_UPSTREAM",
        "evidence_promotion": "NOT_PERFORMED_BY_ALR",
        "scientific_truth_established": False,
    }
    event = {"sequence": len(history), "event_type": "ALR_TECT_TRANSITION_RECEIPT",
             "payload": payload,
             "previous_digest": history[-1]["event_digest"] if history else "0" * 64}
    event["event_digest"] = event_digest(event)
    store.append_event(session_id, event)
    store.verify(session_id)
    return {"status": "RECORDED", "event_digest": event["event_digest"],
            "transition_digest": payload["transition_digest"],
            "evidence_promotion": "NOT_PERFORMED_BY_ALR"}
