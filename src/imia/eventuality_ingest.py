"""Bridge Rust CNF eventuality reports into the authoritative ResearchEventStore.

This adapter records candidate observations only. It does not resolve evidence in
CampaignEvidenceRegistry or make TECT-X claim-state transitions.
"""
from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Any
from uuid import uuid4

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
