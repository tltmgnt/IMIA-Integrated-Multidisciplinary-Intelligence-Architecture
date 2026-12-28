"""Bridge Rust CNF eventuality reports into the authoritative ResearchEventStore.

This adapter records candidate observations only. It does not resolve evidence in
CampaignEvidenceRegistry or make TECT-X claim-state transitions.
"""
from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Any
from uuid import uuid4

from imia.campaign_evidence_registry import CampaignEvidenceRegistry, canonical_digest
from imia.research_event_store import ResearchEventStore, ZERO_DIGEST, event_digest

REPORT_SCHEMA = "imia-cnf-eventuality-assessment-v1"
EVENT_IDS = {f"E{number:03d}" for number in range(1, 21)}


def persist_assessment(
    store: ResearchEventStore,
    session_id: str,
    report: dict[str, Any],
    *,
    occurred_at: str | None = None,
    source_component: str = "imia-cnf",
) -> dict[str, Any]:
    """Append one atomic assessment envelope and return its retained audit event."""
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be the existing ResearchEventStore")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id is required")
    if not isinstance(source_component, str) or not source_component.strip():
        raise ValueError("source_component is required")
    if not isinstance(report, dict) or report.get("schema") != REPORT_SCHEMA:
        raise ValueError("unsupported CNF eventuality assessment schema")
    if report.get("candidate_only") is not True:
        raise ValueError("assessment must be explicitly marked candidate_only")
    if report.get("evidence_promotion") != "NOT_AUTHORIZED":
        raise ValueError("CNF assessment cannot authorize evidence promotion")
    digest = report.get("input_sha256")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("input_sha256 must be a lowercase SHA-256 digest")
    status = report.get("status")
    if status not in {"ASSESSED", "INPUT_REJECTED"}:
        raise ValueError("unsupported assessment status")
    candidates = report.get("events")
    if not isinstance(candidates, list) or not candidates:
        raise ValueError("assessment must retain at least one event candidate")

    normalized = []
    for candidate in candidates:
        if not isinstance(candidate, dict):
            raise TypeError("event candidates must be objects")
        event_id = candidate.get("event_id")
        if event_id not in EVENT_IDS:
            raise ValueError(f"event ID is outside the E001-E020 classifier scope: {event_id!r}")
        evidence = candidate.get("evidence")
        if not isinstance(evidence, list) or not evidence or any(
            not isinstance(item, str) or not item.strip() for item in evidence
        ):
            raise ValueError(f"{event_id} evidence must be a list of nonempty strings")
        normalized.append({
            "occurrence_id": str(uuid4()),
            "event_id": event_id,
            "evidence": list(evidence),
            "input_sha256": digest,
            "classification_status": "CANDIDATE",
        })

    timestamp = occurred_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise ValueError("occurred_at must be a nonempty timestamp")
    history = store.read_events(session_id)
    previous = history[-1]["event_digest"] if history else ZERO_DIGEST
    event = {
        "sequence": len(history),
        "event_type": "CNF_INPUT_ASSESSMENT_RECORDED",
        "payload": {
            "assessment_id": str(uuid4()),
            "assessment_schema": REPORT_SCHEMA,
            "assessment_status": status,
            "occurred_at": timestamp,
            "source_component": source_component,
            "input_sha256": digest,
            "canonical_sha256": report.get("canonical_sha256"),
            "parse_error": report.get("parse_error"),
            "candidate_occurrences": normalized,
            "candidate_only": True,
            "campaign_evidence_resolution": "PENDING",
            "tect_x_governance": "REVIEW_REQUIRED",
            "claim_state_transition": "NONE",
            "evidence_promotion": "NOT_AUTHORIZED",
        },
        "previous_digest": previous,
    }
    event["event_digest"] = event_digest(event)
    store.append_event(session_id, event)
    return event



def request_evidence_review(
    store: ResearchEventStore,
    session_id: str,
    assessment_id: str,
    registry: CampaignEvidenceRegistry,
    claim_id: str,
    evidence_ids: tuple[str, ...] | list[str],
    *,
    requested_by: str,
    rationale: str,
    candidate_occurrence_ids: tuple[str, ...] | list[str] | None = None,
    occurred_at: str | None = None,
) -> dict[str, Any]:
    """Append a review request bound to already-registered, claim-linked evidence.

    This records a human-review request only. It never registers evidence,
    changes a proof claim, or authorizes a TECT-X state transition. Registry
    persistence remains the caller's responsibility.
    """
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be the existing ResearchEventStore")
    if not isinstance(registry, CampaignEvidenceRegistry):
        raise TypeError("registry must be the existing CampaignEvidenceRegistry")
    for name, value in (("session_id", session_id), ("assessment_id", assessment_id),
                        ("claim_id", claim_id), ("requested_by", requested_by),
                        ("rationale", rationale)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} is required")
    if registry.proof_registry.validate():
        raise ValueError("proof registry must validate before evidence review")
    claims = [claim for claim in registry.proof_registry.claims if claim.id == claim_id]
    if len(claims) != 1:
        raise KeyError(f"claim must resolve exactly once: {claim_id}")
    if not isinstance(evidence_ids, (tuple, list)) or not evidence_ids:
        raise ValueError("at least one registered evidence ID is required")
    if any(not isinstance(item, str) or not item.strip() for item in evidence_ids):
        raise ValueError("evidence IDs must be nonempty strings")
    if len(set(evidence_ids)) != len(evidence_ids):
        raise ValueError("duplicate evidence IDs are not allowed")
    claim_evidence = set(claims[0].evidence_ids)
    unresolved = [item for item in evidence_ids if item not in registry.evidence]
    if unresolved:
        raise KeyError("unregistered evidence IDs: " + ", ".join(unresolved))
    unlinked = [item for item in evidence_ids if item not in claim_evidence]
    if unlinked:
        raise ValueError("evidence is not linked to claim: " + ", ".join(unlinked))

    history = store.read_events(session_id)
    assessments = [
        event for event in history
        if event.get("event_type") == "CNF_INPUT_ASSESSMENT_RECORDED"
        and event.get("payload", {}).get("assessment_id") == assessment_id
    ]
    if len(assessments) != 1:
        raise KeyError(f"assessment must resolve exactly once in this session: {assessment_id}")
    assessment = assessments[0]
    if assessment["payload"].get("candidate_only") is not True:
        raise ValueError("linked assessment is not candidate-only")
    if assessment["payload"].get("assessment_status") != "ASSESSED":
        raise ValueError("only successfully assessed inputs can request evidence review")
    available_occurrences = {
        item["occurrence_id"]
        for item in assessment["payload"].get("candidate_occurrences", [])
    }
    if candidate_occurrence_ids is not None and not isinstance(candidate_occurrence_ids, (tuple, list)):
        raise TypeError("candidate_occurrence_ids must be a list or tuple")
    selected_occurrences = (
        sorted(available_occurrences)
        if candidate_occurrence_ids is None
        else list(candidate_occurrence_ids)
    )
    if not selected_occurrences or any(
        not isinstance(item, str) or item not in available_occurrences
        for item in selected_occurrences
    ):
        raise ValueError("candidate occurrence IDs must belong to the linked assessment")
    if len(set(selected_occurrences)) != len(selected_occurrences):
        raise ValueError("duplicate candidate occurrence IDs are not allowed")

    resolved = []
    for evidence_id in evidence_ids:
        record = registry.resolve_evidence(evidence_id)
        errors = record.validate()
        if errors:
            raise ValueError(f"registered evidence {evidence_id} is invalid: " + "; ".join(errors))
        resolved.append({
            "evidence_id": evidence_id,
            "record_digest": record.digest(),
            "source_id": record.source_id,
            "locator": record.locator,
            "evidence_type": record.evidence_type,
        })

    timestamp = occurred_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise ValueError("occurred_at must be a nonempty timestamp")
    previous = history[-1]["event_digest"] if history else ZERO_DIGEST
    event = {
        "sequence": len(history),
        "event_type": "CNF_EVIDENCE_REVIEW_REQUESTED",
        "payload": {
            "review_request_id": str(uuid4()),
            "assessment_id": assessment_id,
            "assessment_event_digest": assessment["event_digest"],
            "candidate_occurrence_ids": selected_occurrences,
            "claim_id": claim_id,
            "claim_statement_digest": canonical_digest(claims[0].statement),
            "registered_evidence": resolved,
            "registry_state_digest": canonical_digest(registry.to_dict()),
            "registry_persistence": "CALLER_MANAGED",
            "requested_by": requested_by,
            "rationale": rationale,
            "occurred_at": timestamp,
            "review_state": "REQUESTED",
            "tect_x_governance": "HUMAN_REVIEW_REQUIRED",
            "claim_state_transition": "NONE",
            "evidence_promotion": "NOT_AUTHORIZED",
            "scientific_truth_established": False,
        },
        "previous_digest": previous,
    }
    event["event_digest"] = event_digest(event)
    store.append_event(session_id, event)
    return event
