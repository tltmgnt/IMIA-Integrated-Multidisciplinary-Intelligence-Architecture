"""Append-only, scoped UEEE evidence supersession (E096).

Supersession records preserve prior evidence and invalidate only explicitly
scoped dependent claims. They do not delete artifacts, rewrite history, or
authorize TECT-X acceptance.
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping, Sequence
from typing import Any

from imia.research_event_store import (
    ZERO_DIGEST,
    ResearchEventIntegrityError,
    ResearchEventStore,
    canonical_json,
    event_digest,
)

EVENT_TYPE = "UEEE_E096_EVIDENCE_SUPERSEDED"
_COMMIT = re.compile(r"^[0-9a-f]{40}$")


class SupersessionEvidenceError(ValueError):
    """Raised when supersession evidence is malformed or unsafe."""


def _identifier(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SupersessionEvidenceError(f"{field} must be a non-empty string")
    return value.strip()


def _identifiers(values: Any, field: str) -> list[str]:
    if not isinstance(values, (list, tuple)) or not values:
        raise SupersessionEvidenceError(f"{field} must be a non-empty sequence")
    result = [_identifier(value, field) for value in values]
    if len(result) != len(set(result)):
        raise SupersessionEvidenceError(f"{field} must contain unique identifiers")
    return sorted(result)


def _lineage(events: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    """Return prior->successor edges; reject ambiguous persisted lineage."""
    edges: dict[str, str] = {}
    for event in events:
        if event.get("event_type") != EVENT_TYPE:
            continue
        payload = event.get("payload", {})
        prior = payload.get("superseded_evidence_id")
        successor = payload.get("superseding_evidence_id")
        if not isinstance(prior, str) or not isinstance(successor, str):
            raise ResearchEventIntegrityError("stored E096 lineage record is malformed")
        if prior in edges and edges[prior] != successor:
            raise ResearchEventIntegrityError("evidence has conflicting supersession successors")
        edges[prior] = successor
    return edges


def _would_cycle(edges: Mapping[str, str], prior: str, successor: str) -> bool:
    if prior == successor:
        return True
    cursor = successor
    visited: set[str] = set()
    while cursor in edges:
        if cursor == prior or cursor in visited:
            return True
        visited.add(cursor)
        cursor = edges[cursor]
    return cursor == prior


def supersede_evidence(
    *,
    store: ResearchEventStore,
    session_id: str,
    context: Mapping[str, Any],
    superseded_evidence_id: str,
    superseding_evidence_id: str,
    reason: str,
    affected_claim_ids: Sequence[str],
    declared_scope_claim_ids: Sequence[str],
) -> dict[str, Any]:
    """Append an E096 relation and return its exact scoped invalidation.

    The successor must be a separately identified evidence record supplied by
    the caller. This function does not verify its scientific validity or
    existence outside the declared record. The affected set must be a subset
    of the explicit scope; no session-wide or implicit claim invalidation occurs.
    """
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be a ResearchEventStore")
    session_id = _identifier(session_id, "session_id")
    if not isinstance(context, Mapping):
        raise SupersessionEvidenceError("context must be a mapping")
    experiment_id = _identifier(context.get("experiment_id"), "experiment_id")
    source_component = _identifier(context.get("source_component"), "source_component")
    source_commit = _identifier(context.get("source_commit"), "source_commit")
    if not _COMMIT.fullmatch(source_commit):
        raise SupersessionEvidenceError("source_commit must be a lowercase full Git SHA")

    prior = _identifier(superseded_evidence_id, "superseded_evidence_id")
    successor = _identifier(superseding_evidence_id, "superseding_evidence_id")
    why = _identifier(reason, "reason")
    affected = _identifiers(affected_claim_ids, "affected_claim_ids")
    scope = _identifiers(declared_scope_claim_ids, "declared_scope_claim_ids")
    outside_scope = sorted(set(affected) - set(scope))
    if outside_scope:
        raise SupersessionEvidenceError(
            "affected_claim_ids must be a subset of declared_scope_claim_ids"
        )

    history = store.read_events(session_id)
    edges = _lineage(history)
    if prior in edges:
        if edges[prior] != successor:
            raise SupersessionEvidenceError("evidence already has a different superseding record")
        existing = [
            event for event in history
            if event.get("event_type") == EVENT_TYPE
            and event.get("payload", {}).get("superseded_evidence_id") == prior
        ]
        if len(existing) != 1:
            raise ResearchEventIntegrityError("duplicate E096 records for superseded evidence")
        old = existing[0]["payload"]
        if (old.get("reason") != why
                or old.get("affected_claim_ids") != affected
                or old.get("declared_scope_claim_ids") != scope):
            raise SupersessionEvidenceError("supersession retry conflicts with prior record")
        return {**existing[0], "idempotent_replay": True}

    if _would_cycle(edges, prior, successor):
        raise SupersessionEvidenceError("supersession relation would create a cycle")

    payload = {
        "event_id": "E096",
        "disposition": "SUPERSEDED",
        "experiment_id": experiment_id,
        "source_component": source_component,
        "source_commit": source_commit,
        "superseded_evidence_id": prior,
        "superseding_evidence_id": successor,
        "reason": why,
        "declared_scope_claim_ids": scope,
        "affected_claim_ids": affected,
        "invalidated_claim_ids": affected,
        "unaffected_in_scope_claim_ids": sorted(set(scope) - set(affected)),
        "historical_record_retained": True,
        "artifact_deletion": "NONE",
        "claim_state_transition": "NONE",
        "evidence_promotion": "NOT_AUTHORIZED",
        "tect_x_governance": "REVIEW_REQUIRED",
        "successor_validity": "NOT_ASSESSED",
    }
    fingerprint = hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
    payload["record_fingerprint"] = fingerprint
    event = {
        "sequence": len(history),
        "event_type": EVENT_TYPE,
        "payload": payload,
        "previous_digest": history[-1]["event_digest"] if history else ZERO_DIGEST,
    }
    event["event_digest"] = event_digest(event)
    try:
        store.append_event(session_id, event)
    except ResearchEventIntegrityError:
        # A concurrent identical append is idempotent; conflicting writes fail closed.
        concurrent = store.read_events(session_id)
        matches = [
            item for item in concurrent
            if item.get("event_type") == EVENT_TYPE
            and item.get("payload", {}).get("superseded_evidence_id") == prior
        ]
        if len(matches) != 1 or matches[0]["payload"].get("record_fingerprint") != fingerprint:
            raise
        return {**matches[0], "idempotent_replay": True}
    return {**event, "idempotent_replay": False}


def get_supersession_lineage(
    store: ResearchEventStore, session_id: str,
) -> list[dict[str, Any]]:
    """Return verified E096 history without mutating or collapsing prior records."""
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be a ResearchEventStore")
    session_id = _identifier(session_id, "session_id")
    history = store.read_events(session_id)
    _lineage(history)
    return [dict(event) for event in history if event.get("event_type") == EVENT_TYPE]
