"""Reconcile TECT approvals using authoritative, integrity-checked store readers.

The approval guard receipt is read only after SQLite integrity_check succeeds.
The ResearchEventStore reader verifies the complete per-session hash chain and
stored head before journal observations are interpreted. Reconciliation is
read-only and never authorizes retry or evidence promotion.
"""
from __future__ import annotations

import sqlite3
from typing import Any

from imia.approval_outcome_reconciliation import classify_approval_outcome
from imia.durable_approval_guard import DurableApprovalConsumptionGuard
from imia.research_event_store import (
    ResearchEventIntegrityError,
    ResearchEventStore,
    ResearchEventStoreError,
)

TRANSITION_EVENT = "TECT_X_TRANSITION_RECORDED"
INTENT_EVENT = "TECT_X_TRANSITION_AUTHORIZATION_REQUESTED"
FAILED_EVENT = "TECT_X_TRANSITION_AUTHORIZATION_FAILED"


def _quarantine(approval_id: str, status: str, **details: Any) -> dict[str, Any]:
    return {
        "approval_id": approval_id,
        "status": status,
        "recommended_action": "QUARANTINE_READ_ONLY",
        "storage_mutated": False,
        "retry_authorized": False,
        "evidence_promoted": False,
        "scientific_truth_established": False,
        "snapshot_assurance": "AUTHORITATIVE_READERS_COMPLETED_AND_VERIFIED",
        **details,
    }


def reconcile_authoritative_approval(
    approval_id: str,
    *,
    guard: DurableApprovalConsumptionGuard,
    event_store: ResearchEventStore,
    session_id: str,
    required_policy_version: int,
) -> dict[str, Any]:
    """Read both stores and reconcile exactly one intent/terminal journal chain.

    Duplicate, missing, stale, and contradictory journal records fail closed.
    The host's expected policy version is mandatory; omission is rejected by
    the function signature rather than silently disabling freshness checks.
    Read/integrity failures propagate; they are never converted into absence.
    """
    if not isinstance(guard, DurableApprovalConsumptionGuard):
        raise TypeError("guard must be a DurableApprovalConsumptionGuard")
    if not isinstance(event_store, ResearchEventStore):
        raise TypeError("event_store must be a ResearchEventStore")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id is required")
    if not isinstance(approval_id, str) or not approval_id.strip():
        raise ValueError("approval_id is required")

    try:
        consumption_verification = guard.verify_lookup(
            approval_id, required_policy_version=required_policy_version,
        )
    except sqlite3.OperationalError as exc:
        return _quarantine(
            approval_id, "AUTHORITATIVE_READ_UNAVAILABLE",
            failed_source="approval_guard",
            failure_type=type(exc).__name__,
            snapshot_assurance="AUTHORITATIVE_READ_NOT_COMPLETED",
        )
    except sqlite3.DatabaseError as exc:
        return _quarantine(
            approval_id, "AUTHORITATIVE_READ_INTEGRITY_FAILURE",
            failed_source="approval_guard",
            failure_type=type(exc).__name__,
            snapshot_assurance="AUTHORITATIVE_READ_NOT_COMPLETED",
        )

    policy_failures = {
        "POLICY_VERSION_UNAVAILABLE": "AUTHORITATIVE_POLICY_VERSION_UNAVAILABLE",
        "STALE_POLICY_SNAPSHOT": "AUTHORITATIVE_POLICY_SNAPSHOT_STALE",
        "POLICY_VERSION_MISMATCH": "AUTHORITATIVE_POLICY_VERSION_MISMATCH",
    }
    if consumption_verification.status in policy_failures:
        return _quarantine(
            approval_id, policy_failures[consumption_verification.status],
            failed_source="approval_guard_policy",
            policy_version=consumption_verification.policy_version,
            required_policy_version=consumption_verification.required_policy_version,
            verification_method=consumption_verification.verification_method,
            snapshot_assurance="AUTHORITATIVE_POLICY_NOT_VERIFIED",
        )
    try:
        history = event_store.read_events(session_id)
    except sqlite3.OperationalError as exc:
        return _quarantine(
            approval_id, "AUTHORITATIVE_READ_UNAVAILABLE",
            failed_source="event_store",
            failure_type=type(exc).__name__,
            snapshot_assurance="AUTHORITATIVE_READ_NOT_COMPLETED",
        )
    except ResearchEventIntegrityError as exc:
        return _quarantine(
            approval_id, "AUTHORITATIVE_READ_INTEGRITY_FAILURE",
            failed_source="event_store",
            failure_type=type(exc).__name__,
            snapshot_assurance="AUTHORITATIVE_READ_NOT_COMPLETED",
        )
    except (sqlite3.DatabaseError, ResearchEventStoreError) as exc:
        return _quarantine(
            approval_id, "AUTHORITATIVE_READ_FAILED",
            failed_source="event_store",
            failure_type=type(exc).__name__,
            snapshot_assurance="AUTHORITATIVE_READ_NOT_COMPLETED",
        )
    if consumption_verification.status == "UNAUTHENTICATED":
        return _quarantine(
            approval_id, "UNAUTHENTICATED_CONSUMPTION_RECEIPT",
            receipt_version=consumption_verification.receipt_version,
            verification_method=consumption_verification.verification_method,
            key_id=None,
        )
    if consumption_verification.status not in {"AUTHENTICATED", "NOT_PRESENT"}:
        return _quarantine(
            approval_id, "UNRECOGNIZED_CONSUMPTION_VERIFICATION_STATUS",
            verification_status=consumption_verification.status,
        )
    consumption = (
        dict(consumption_verification.receipt)
        if consumption_verification.receipt is not None else None
    )
    intents = [
        event for event in history
        if event.get("event_type") == INTENT_EVENT
        and isinstance(event.get("payload"), dict)
        and event["payload"].get("approval_id") == approval_id
    ]
    transitions = [
        event for event in history
        if event.get("event_type") == TRANSITION_EVENT
        and isinstance(event.get("payload"), dict)
        and event["payload"].get("approval_id") == approval_id
    ]
    failures = [
        event for event in history
        if event.get("event_type") == FAILED_EVENT
        and isinstance(event.get("payload"), dict)
        and event["payload"].get("approval_id") == approval_id
    ]
    terminal_count = len(transitions) + len(failures)

    if len(intents) > 1:
        return _quarantine(
            approval_id, "DUPLICATE_AUTHORIZATION_INTENTS",
            intent_count=len(intents), transition_count=len(transitions),
            failure_count=len(failures),
        )
    if terminal_count > 1:
        return _quarantine(
            approval_id, "CONTRADICTORY_OR_DUPLICATE_TERMINALS",
            intent_count=len(intents), transition_count=len(transitions),
            failure_count=len(failures),
        )
    if terminal_count == 1 and len(intents) == 0:
        return _quarantine(
            approval_id, "TERMINAL_WITHOUT_AUTHORIZATION_INTENT",
            transition_count=len(transitions), failure_count=len(failures),
        )
    if len(intents) == 1 and terminal_count == 0:
        intent = intents[0].get("payload", {})
        return {
            **classify_approval_outcome(
                approval_id, consumption_receipt=consumption,
                transition_receipt=None,
            ),
            "status": "INTENT_WITHOUT_TERMINAL",
            "recommended_action": "BLOCK_AND_REQUIRE_MANUAL_RECONCILIATION",
            "intent_record_id": intent.get("record_id"),
            "snapshot_assurance": "AUTHORITATIVE_READERS_COMPLETED_AND_VERIFIED",
            "session_id": session_id,
            "intent_count": 1,
            "transition_count": 0,
            "failure_count": 0,
        }

    if transitions:
        intent_payload = intents[0].get("payload", {})
        terminal_payload = transitions[0].get("payload", {})
        if terminal_payload.get("supersedes") != intent_payload.get("record_id"):
            return _quarantine(
                approval_id, "STALE_OR_UNMATCHED_TRANSITION",
                intent_count=1, transition_count=1, failure_count=0,
            )
        intent_digest = intent_payload.get("approval_request_digest")
        terminal_digest = terminal_payload.get("approval_request_digest")
        if (
            not isinstance(intent_payload.get("record_id"), str)
            or not intent_payload["record_id"].strip()
            or not isinstance(intent_digest, str)
            or len(intent_digest) != 64
            or any(char not in "0123456789abcdef" for char in intent_digest)
            or intent_digest != terminal_digest
        ):
            return _quarantine(
                approval_id, "AUTHORIZATION_DIGEST_CONFLICT",
                intent_count=1, transition_count=1, failure_count=0,
            )
        transition = {
            "approval_id": approval_id,
            "request_digest": terminal_digest,
        }
        result = classify_approval_outcome(
            approval_id, consumption_receipt=consumption,
            transition_receipt=transition,
        )
    elif failures:
        intent_payload = intents[0].get("payload", {})
        terminal_payload = failures[0].get("payload", {})
        if terminal_payload.get("supersedes") != intent_payload.get("record_id"):
            return _quarantine(
                approval_id, "STALE_OR_UNMATCHED_FAILURE",
                intent_count=1, transition_count=0, failure_count=1,
            )
        intent_digest = intent_payload.get("approval_request_digest")
        if (
            not isinstance(intent_payload.get("record_id"), str)
            or not intent_payload["record_id"].strip()
            or not isinstance(intent_digest, str)
            or len(intent_digest) != 64
            or any(char not in "0123456789abcdef" for char in intent_digest)
            or terminal_payload.get("approval_request_digest") != intent_digest
        ):
            return _quarantine(
                approval_id, "AUTHORIZATION_DIGEST_CONFLICT",
                intent_count=1, transition_count=0, failure_count=1,
            )
        if consumption is not None:
            return _quarantine(
                approval_id, "FAILED_TERMINAL_CONTRADICTS_CONSUMPTION",
                intent_count=1, transition_count=0, failure_count=1,
            )
        result = {
            "approval_id": approval_id,
            "status": "AUTHORIZATION_FAILED",
            "recommended_action": "REQUIRE_NEW_INDEPENDENT_APPROVAL",
            "storage_mutated": False,
            "retry_authorized": False,
            "evidence_promoted": False,
            "scientific_truth_established": False,
        }
    else:
        result = classify_approval_outcome(
            approval_id, consumption_receipt=consumption,
            transition_receipt=None,
        )

    return {
        **result,
        "snapshot_assurance": "AUTHORITATIVE_READERS_COMPLETED_AND_VERIFIED",
        "consumption_verification": consumption_verification.status,
        "consumption_verification_method": consumption_verification.verification_method,
        "session_id": session_id,
        "intent_count": len(intents),
        "transition_count": len(transitions),
        "failure_count": len(failures),
    }
