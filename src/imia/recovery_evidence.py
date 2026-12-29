"""Append-only recording of campaign reproduction artifacts for later review.

A valid digest and distinct operator/implementation/environment identifiers establish
record consistency, not identity authentication or proof that an independent run occurred.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

from imia.campaign_evidence_registry import CampaignEvidenceRegistry, canonical_digest
from imia.research_event_store import (
    ResearchEventIntegrityError,
    ResearchEventStore,
    ZERO_DIGEST,
    canonical_json,
    event_digest,
)

EVENT_TYPE = "INDEPENDENT_REPRODUCTION_ARTIFACT_RECORDED"


def record_reproduction_artifact(
    store: ResearchEventStore,
    session_id: str,
    registry: CampaignEvidenceRegistry,
    run_id: str,
    *,
    recorded_at: str | None = None,
) -> dict[str, Any]:
    """Persist a validated reproduction artifact without changing claim governance.

    The registered campaign record must pass CampaignEvidenceRegistry validation.
    The event stores a content fingerprint and provenance identifiers, not the
    potentially large output payload (whose canonical digest is retained).
    Repeated calls for the same run and same content return the original event.
    A changed record under the same run ID fails closed.
    """
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be a ResearchEventStore")
    if not isinstance(registry, CampaignEvidenceRegistry):
        raise TypeError("registry must be a CampaignEvidenceRegistry")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id is required")
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError("run_id is required")
    record = registry.campaigns.get(run_id)
    if record is None:
        raise KeyError(f"campaign run is not registered: {run_id}")
    validation = registry.validate_campaign(record)
    if not validation.valid:
        raise ValueError("campaign reproduction validation failed: " + "; ".join(validation.errors))
    if not (
        validation.output_digest_verified
        and validation.reproduction_digest_verified
        and validation.reproduction_output_matches
    ):
        raise ValueError("reproduction artifact digest and output agreement are required")

    reproduction = record.reproduction
    resolved_evidence = [
        {"evidence_id": evidence_id, "evidence_digest": digest}
        for evidence_id, digest in validation.resolved_evidence
    ]
    details = {
        "run_id": record.run_id,
        "problem_id": record.problem_id,
        "claim_id": record.claim_id,
        "primary_implementation_id": record.implementation_id,
        "primary_operator_id": record.operator_id,
        "primary_environment_id": record.environment_id,
        "reproduction_id": reproduction.reproduction_id,
        "reproduction_implementation_id": reproduction.implementation_id,
        "reproduction_operator_id": reproduction.operator_id,
        "reproduction_environment_id": reproduction.environment_id,
        "reproduction_method": reproduction.method,
        "reproduction_executed_at": reproduction.executed_at,
        "input_digest": reproduction.input_digest or record.configuration.get("input_digest"),
        "primary_output_digest": record.output_digest,
        "reproduction_output_digest": reproduction.payload_digest,
        "evidence": resolved_evidence,
        "output_agreement": True,
        "identity_authentication": "NOT_ESTABLISHED",
        "independent_execution": "ASSERTED_BY_REGISTERED_ARTIFACT_NOT_INDEPENDENTLY_OBSERVED",
        "claim_state_transition": "NONE",
        "evidence_promotion": "NOT_AUTHORIZED",
        "tect_x_governance": "REVIEW_REQUIRED",
    }
    fingerprint = hashlib.sha256(canonical_json(details).encode("utf-8")).hexdigest()
    history = store.read_events(session_id)
    prior = [
        event for event in history
        if event.get("event_type") == EVENT_TYPE
        and event.get("payload", {}).get("run_id") == run_id
    ]
    if len(prior) > 1:
        raise ResearchEventIntegrityError("multiple reproduction records exist for campaign run")
    if prior:
        if prior[0]["payload"].get("record_fingerprint") != fingerprint:
            raise ValueError("campaign run already has a different reproduction record")
        return prior[0]

    timestamp = recorded_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise ValueError("recorded_at must be a nonempty timestamp")
    payload = {
        "recorded_at": timestamp,
        **details,
        "record_fingerprint": fingerprint,
        "reproduction_claim_status": "RECORDED_UNVERIFIED",
    }
    previous = history[-1]["event_digest"] if history else ZERO_DIGEST
    event = {
        "sequence": len(history),
        "event_type": EVENT_TYPE,
        "payload": payload,
        "previous_digest": previous,
    }
    event["event_digest"] = event_digest(event)
    try:
        store.append_event(session_id, event)
    except ResearchEventIntegrityError:
        concurrent = [
            item for item in store.read_events(session_id)
            if item.get("event_type") == EVENT_TYPE
            and item.get("payload", {}).get("run_id") == run_id
        ]
        if len(concurrent) != 1:
            raise
        if concurrent[0]["payload"].get("record_fingerprint") != fingerprint:
            raise ValueError("campaign run concurrently recorded with different reproduction content")
        return concurrent[0]
    return event
