"""Append-only lifecycle records for TGA integrity attestations.

This module reuses ResearchEventStore as the sole durable event journal. It does
not create an evidence registry, authenticate an attestation, or authorize TECT-X
claim transitions.
"""
from __future__ import annotations

from typing import Any

from .research_event_store import ResearchEventStore, event_digest
from .tga_adapters import (
    SCIENTIFIC_SYSTEM_ADAPTER_VERSION,
    create_integrity_attestation,
    verify_integrity_attestation,
)

ATTESTATION_RECORDED = "TGA_INTEGRITY_ATTESTATION_RECORDED"
ATTESTATION_REVALIDATED = "TGA_INTEGRITY_ATTESTATION_REVALIDATED"
ATTESTATION_INVALIDATED = "TGA_INTEGRITY_ATTESTATION_INVALIDATED"


def _append(store: ResearchEventStore, session_id: str, event_type: str,
            payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be a ResearchEventStore")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id is required")
    history = store.read_events(session_id)
    sequence = len(history)
    previous = history[-1]["event_digest"] if history else "0" * 64
    event = {
        "sequence": sequence,
        "event_type": event_type,
        "payload": payload,
        "previous_digest": previous,
        "event_digest": "",
    }
    event["event_digest"] = event_digest(event)
    store.append_event(session_id, event)
    return event


def record_tga_attestation(
    store: ResearchEventStore,
    session_id: str,
    envelope: Any,
    *,
    actor: str,
    rationale: str,
) -> dict[str, Any]:
    """Validate and append a new unsigned integrity attestation record."""
    if not isinstance(actor, str) or not actor.strip():
        raise ValueError("actor is required")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError("rationale is required")
    attestation = create_integrity_attestation(envelope)
    return _append(
        store,
        session_id,
        ATTESTATION_RECORDED,
        {
            "attestation": attestation,
            "state_id": envelope["state_id"],
            "revision": envelope["revision"],
            "state_digest": attestation["state_digest"],
            "actor": actor,
            "rationale": rationale,
            "assurance": "UNSIGNED_INTEGRITY_BINDING",
        },
    )


def revalidate_tga_attestation(
    store: ResearchEventStore,
    session_id: str,
    attestation_event_sequence: int,
    envelope: Any,
    *,
    actor: str,
    rationale: str,
    expected_adapter_version: str = SCIENTIFIC_SYSTEM_ADAPTER_VERSION,
) -> dict[str, Any]:
    """Append a revalidation or invalidation event; never rewrite prior history."""
    if not isinstance(actor, str) or not actor.strip():
        raise ValueError("actor is required")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError("rationale is required")
    history = store.read_events(session_id)
    if (
        isinstance(attestation_event_sequence, bool)
        or not isinstance(attestation_event_sequence, int)
        or attestation_event_sequence < 0
        or attestation_event_sequence >= len(history)
    ):
        raise ValueError("attestation_event_sequence does not identify a stored event")
    original = history[attestation_event_sequence]
    if original["event_type"] != ATTESTATION_RECORDED:
        raise ValueError("referenced event is not a TGA attestation record")
    payload = original["payload"]
    if not isinstance(payload, dict) or not isinstance(payload.get("attestation"), dict):
        raise TypeError("stored TGA attestation record must contain an attestation object")

    result = verify_integrity_attestation(
        envelope,
        payload["attestation"],
        expected_adapter_version=expected_adapter_version,
    )
    event_type = (
        ATTESTATION_REVALIDATED
        if result["status"] == "CONTENT_BOUND_UNAUTHENTICATED"
        else ATTESTATION_INVALIDATED
    )
    return _append(
        store,
        session_id,
        event_type,
        {
            "attestation_event_sequence": attestation_event_sequence,
            "attestation_event_digest": original["event_digest"],
            "state_id": payload.get("state_id"),
            "status": result["status"],
            "valid": result["valid"],
            "reasons": result["reasons"],
            "actor": actor,
            "rationale": rationale,
            "assurance_boundary": (
                "Lifecycle history is append-only in ResearchEventStore. "
                "This record does not authenticate the actor or attestation."
            ),
        },
    )
