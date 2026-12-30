"""Durable UEEE execution and recovery receipts in the authoritative event store.

This adapter persists engine receipts; it does not create a parallel journal,
verify external identities, promote coverage, or authorize claim transitions.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from .research_event_store import (
    ZERO_DIGEST,
    ResearchEventStore,
    event_digest,
)

EXECUTION_RECORDED = "UEEE_SCENARIO_EXECUTION_RECORDED"
RECOVERY_RECORDED = "UEEE_SCENARIO_RECOVERY_RECORDED"
_SCENARIO_ID = re.compile(
    r"^(?:[A-L](?:0[1-9]|10)|X(?:0[1-9]|1[0-9]|20)|"
    r"E(?:00[1-9]|0[1-9][0-9]|1[0-5][0-9]|160))$"
)
_COMMIT = re.compile(r"^[0-9a-fA-F]{40}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class UEEEReceiptError(ValueError):
    """A UEEE receipt failed persistence-contract validation."""


def _required_text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise UEEEReceiptError(f"{name} is required")
    return value.strip()


def _validate_identity(
    scenario_id: Any, occurrence_id: Any, source_commit: Any, inventory_digest: Any
) -> tuple[str, str, str, str]:
    scenario = _required_text(scenario_id, "scenario_id")
    if not _SCENARIO_ID.fullmatch(scenario):
        raise UEEEReceiptError(f"unknown or malformed scenario identifier: {scenario}")
    occurrence = _required_text(occurrence_id, "occurrence_id")
    commit = _required_text(source_commit, "source_commit")
    if not _COMMIT.fullmatch(commit):
        raise UEEEReceiptError("source_commit must be a full 40-character hexadecimal SHA")
    digest = _required_text(inventory_digest, "inventory_digest")
    if not _SHA256.fullmatch(digest):
        raise UEEEReceiptError("inventory_digest must be a lowercase SHA-256 digest")
    return scenario, occurrence, commit.lower(), digest


def _append(
    store: ResearchEventStore, session_id: str, event_type: str, payload: dict[str, Any],
) -> dict[str, Any]:
    history = store.read_events(session_id)
    occurrence_id = payload.get("occurrence_id") or payload.get("recovery_occurrence_id")
    for prior in history:
        prior_payload = prior.get("payload", {})
        if isinstance(prior_payload, dict):
            prior_id = prior_payload.get("occurrence_id") or prior_payload.get("recovery_occurrence_id")
            if prior_id == occurrence_id:
                raise UEEEReceiptError("duplicate occurrence ID in append-only session history")
    event = {
        "sequence": len(history),
        "event_type": event_type,
        "payload": payload,
        "previous_digest": history[-1]["event_digest"] if history else ZERO_DIGEST,
        "event_digest": "",
    }
    event["event_digest"] = event_digest(event)
    store.append_event(session_id, event)
    return event


def persist_execution_receipt(
    store: ResearchEventStore,
    session_id: str,
    receipt: Mapping[str, Any],
    *,
    inventory_digest: str,
) -> dict[str, Any]:
    """Persist a UEEE engine receipt; every receipt remains non-promoting."""
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be a ResearchEventStore")
    session_id = _required_text(session_id, "session_id")
    if not isinstance(receipt, Mapping):
        raise TypeError("receipt must be a mapping")
    scenario, occurrence, commit, inventory = _validate_identity(
        receipt.get("scenario_id"), receipt.get("occurrence_id"),
        receipt.get("source_commit"), inventory_digest,
    )
    executor = _required_text(receipt.get("executor_id"), "executor_id")
    environment = _required_text(receipt.get("environment_id"), "environment_id")
    attempt = receipt.get("attempt")
    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt < 1:
        raise UEEEReceiptError("attempt must be a positive integer")
    evidence_refs = receipt.get("evidence_refs")
    if not isinstance(evidence_refs, list) or any(
        not isinstance(ref, str) or not ref.strip() for ref in evidence_refs
    ):
        raise UEEEReceiptError("evidence_refs must be a list of non-empty strings")
    disposition = _required_text(receipt.get("disposition"), "disposition")
    if disposition not in {"HANDLED", "REJECTED", "REVALIDATE", "ESCALATED", "BLOCKED", "QUARANTINED", "HANDLER_FAILED"}:
        raise UEEEReceiptError("unknown execution disposition")
    recovery = _required_text(receipt.get("recovery"), "recovery")
    if recovery not in {"NONE", "RETRY_SAME_ATTEMPT", "CREATE_LINKED_ATTEMPT", "QUARANTINE", "ESCALATE", "MANUAL_RECONCILIATION"}:
        raise UEEEReceiptError("unknown recovery action")
    summary = _required_text(receipt.get("summary"), "summary")
    if receipt.get("promotion") != "NOT_AUTHORIZED":
        raise UEEEReceiptError("execution receipts cannot authorize evidence or claim promotion")
    handler_ref = receipt.get("handler_ref")
    if handler_ref is not None:
        handler_ref = _required_text(handler_ref, "handler_ref")

    payload = {
        "schema": "imia.ueee.execution_receipt.v1",
        "scenario_id": scenario,
        "occurrence_id": occurrence,
        "source_commit": commit,
        "inventory_digest": inventory,
        "handler_ref": handler_ref,
        "executor_id": executor,
        "environment_id": environment,
        "attempt": attempt,
        "evidence_refs": list(evidence_refs),
        "disposition": disposition,
        "recovery": recovery,
        "summary": summary,
        "promotion": "NOT_AUTHORIZED",
        "assurance_boundary": {
            "coverage_promoted": False,
            "claim_transition_performed": False,
            "tect_x_decision_required": True,
        },
    }
    return _append(store, session_id, EXECUTION_RECORDED, payload)


def persist_recovery_receipt(
    store: ResearchEventStore,
    session_id: str,
    receipt: Mapping[str, Any],
    *,
    inventory_digest: str,
) -> dict[str, Any]:
    """Persist a linked recovery occurrence without rewriting the original."""
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be a ResearchEventStore")
    session_id = _required_text(session_id, "session_id")
    if not isinstance(receipt, Mapping):
        raise TypeError("receipt must be a mapping")
    scenario, recovery_id, commit, inventory = _validate_identity(
        receipt.get("scenario_id"), receipt.get("recovery_occurrence_id"),
        receipt.get("source_commit"), inventory_digest,
    )
    original_id = _required_text(receipt.get("original_occurrence_id"), "original_occurrence_id")
    if original_id == recovery_id:
        raise UEEEReceiptError("recovery must use a distinct occurrence ID")
    if receipt.get("linked_to_original") is not True:
        raise UEEEReceiptError("recovery must link to the original occurrence")
    executor = _required_text(receipt.get("executor_id"), "executor_id")
    attempt = receipt.get("attempt")
    original_attempt = receipt.get("original_attempt")
    for name, value in (("attempt", attempt), ("original_attempt", original_attempt)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise UEEEReceiptError(f"{name} must be a positive integer")
    idempotent = receipt.get("operation_idempotent")
    if not isinstance(idempotent, bool):
        raise UEEEReceiptError("operation_idempotent must be boolean")
    if idempotent and attempt != original_attempt:
        raise UEEEReceiptError("idempotent retry must retain the original attempt number")
    if not idempotent and attempt <= original_attempt:
        raise UEEEReceiptError("non-idempotent recovery must use a newer linked attempt")
    evidence_refs = receipt.get("evidence_refs")
    if not isinstance(evidence_refs, list) or not evidence_refs or any(
        not isinstance(ref, str) or not ref.strip() for ref in evidence_refs
    ):
        raise UEEEReceiptError("recovery requires non-empty evidence references")
    action = _required_text(receipt.get("action"), "action")
    if action not in {"NONE", "RETRY_SAME_ATTEMPT", "CREATE_LINKED_ATTEMPT", "QUARANTINE", "ESCALATE", "MANUAL_RECONCILIATION"}:
        raise UEEEReceiptError("unknown recovery action")
    history = store.read_events(session_id)
    original = next((item for item in history if item.get("payload", {}).get("occurrence_id") == original_id), None)
    if original is None:
        raise UEEEReceiptError("original occurrence is not present in the authoritative session history")
    original_payload = original.get("payload", {})
    if original_payload.get("scenario_id") != scenario or original_payload.get("source_commit") != commit:
        raise UEEEReceiptError("recovery must preserve the original scenario and exact source commit")
    payload = {
        "schema": "imia.ueee.recovery_receipt.v1",
        "scenario_id": scenario,
        "original_occurrence_id": original_id,
        "recovery_occurrence_id": recovery_id,
        "source_commit": commit,
        "inventory_digest": inventory,
        "executor_id": executor,
        "attempt": attempt,
        "original_attempt": original_attempt,
        "operation_idempotent": idempotent,
        "linked_to_original": True,
        "evidence_refs": list(evidence_refs),
        "action": action,
        "promotion": "NOT_AUTHORIZED",
        "assurance_boundary": {
            "original_occurrence_preserved": True,
            "coverage_promoted": False,
            "claim_transition_performed": False,
            "tect_x_decision_required": True,
        },
    }
    return _append(store, session_id, RECOVERY_RECORDED, payload)
