"""Reconcile TECT approvals using authoritative, integrity-checked store readers.

The approval guard receipt is read only after SQLite integrity_check succeeds.
The ResearchEventStore reader verifies the complete per-session hash chain and
stored head before a missing transition is interpreted as absence.
"""
from __future__ import annotations

from typing import Any

from imia.approval_outcome_reconciliation import classify_approval_outcome
from imia.durable_approval_guard import DurableApprovalConsumptionGuard
from imia.research_event_store import ResearchEventStore

TRANSITION_EVENT = "TECT_X_TRANSITION_RECORDED"


def reconcile_authoritative_approval(
    approval_id: str,
    *,
    guard: DurableApprovalConsumptionGuard,
    event_store: ResearchEventStore,
    session_id: str,
) -> dict[str, Any]:
    """Read both stores authoritatively, then classify their matching receipts.

    Read/integrity failures propagate; they are never converted into an absent
    receipt. Multiple terminal transitions for one approval are quarantined.
    """
    if not isinstance(guard, DurableApprovalConsumptionGuard):
        raise TypeError("guard must be a DurableApprovalConsumptionGuard")
    if not isinstance(event_store, ResearchEventStore):
        raise TypeError("event_store must be a ResearchEventStore")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id is required")
    if not isinstance(approval_id, str) or not approval_id.strip():
        raise ValueError("approval_id is required")

    consumption = guard.verified_lookup(approval_id)
    history = event_store.read_events(session_id)
    transitions = [
        event.get("payload", {})
        for event in history
        if event.get("event_type") == TRANSITION_EVENT
        and isinstance(event.get("payload"), dict)
        and event["payload"].get("approval_id") == approval_id
    ]
    if len(transitions) > 1:
        return {
            "approval_id": approval_id,
            "status": "AMBIGUOUS_TRANSITION_HISTORY",
            "recommended_action": "QUARANTINE_READ_ONLY",
            "transition_count": len(transitions),
            "storage_mutated": False,
            "retry_authorized": False,
            "evidence_promoted": False,
            "scientific_truth_established": False,
            "snapshot_assurance": "AUTHORITATIVE_READERS_COMPLETED_AND_VERIFIED",
        }

    transition = None
    if transitions:
        payload = transitions[0]
        transition = {
            "approval_id": payload.get("approval_id"),
            "request_digest": payload.get("approval_request_digest"),
        }

    result = classify_approval_outcome(
        approval_id,
        consumption_receipt=consumption,
        transition_receipt=transition,
    )
    return {
        **result,
        "snapshot_assurance": "AUTHORITATIVE_READERS_COMPLETED_AND_VERIFIED",
        "session_id": session_id,
        "transition_count": len(transitions),
    }
