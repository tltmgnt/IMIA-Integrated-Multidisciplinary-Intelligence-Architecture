"""Bridge Rust CNF eventuality reports into the authoritative ResearchEventStore.

This adapter records candidate observations only. It does not resolve evidence in
CampaignEvidenceRegistry or make TECT-X claim-state transitions.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from imia.campaign_evidence_registry import CampaignEvidenceRegistry, canonical_digest
from imia.research_event_store import (
    ResearchEventIntegrityError,
    ResearchEventStore,
    ZERO_DIGEST,
    canonical_json,
    event_digest,
)

REPORT_SCHEMA = "imia-cnf-eventuality-assessment-v1"
EVENT_IDS = {f"E{number:03d}" for number in range(1, 21)}


def persist_assessment(
    store: ResearchEventStore,
    session_id: str,
    report: dict[str, Any],
    *,
    source_bytes: bytes,
    occurred_at: str | None = None,
    source_component: str = "imia-cnf",
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    """Append an assessment; an optional key makes retries return the first record.

    Reusing a key with different assessment content fails closed. Without a key,
    each call is a distinct attempt, preserving the original append semantics.
    """
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be the existing ResearchEventStore")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id is required")
    if not isinstance(source_component, str) or not source_component.strip():
        raise ValueError("source_component is required")
    if idempotency_key is not None and (
        not isinstance(idempotency_key, str)
        or not idempotency_key.strip()
        or len(idempotency_key) > 256
    ):
        raise ValueError("idempotency_key must be a nonempty string of at most 256 characters")
    if not isinstance(report, dict) or report.get("schema") != REPORT_SCHEMA:
        raise ValueError("unsupported CNF eventuality assessment schema")
    if not isinstance(source_bytes, bytes):
        raise TypeError("source_bytes must be the exact original DIMACS byte sequence")
    if report.get("candidate_only") is not True:
        raise ValueError("assessment must be explicitly marked candidate_only")
    if report.get("evidence_promotion") != "NOT_AUTHORIZED":
        raise ValueError("CNF assessment cannot authorize evidence promotion")
    expected_fields = {
        "schema", "status", "input_sha256", "canonical_sha256", "events",
        "parse_error", "candidate_only", "evidence_promotion",
    }
    if set(report) != expected_fields:
        raise ValueError("assessment report fields do not match the v1 schema")

    digest = report.get("input_sha256")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("input_sha256 must be a lowercase SHA-256 digest")
    computed_input_digest = hashlib.sha256(source_bytes).hexdigest()
    if digest != computed_input_digest:
        raise ValueError("input_sha256 does not match the supplied original source bytes")
    canonical_digest_value = report.get("canonical_sha256")
    if canonical_digest_value is not None and (
        not isinstance(canonical_digest_value, str)
        or not re.fullmatch(r"[0-9a-f]{64}", canonical_digest_value)
    ):
        raise ValueError("canonical_sha256 must be null or a lowercase SHA-256 digest")

    status = report.get("status")
    parse_error = report.get("parse_error")
    if not isinstance(status, str) or status not in {"ASSESSED", "INPUT_REJECTED"}:
        raise ValueError("unsupported assessment status")
    if parse_error is not None and (
        not isinstance(parse_error, str) or not parse_error.strip() or len(parse_error) > 4096
    ):
        raise ValueError("parse_error must be null or a bounded nonempty string")
    if status == "ASSESSED" and parse_error is not None:
        raise ValueError("ASSESSED reports cannot contain a parse error")
    if status == "INPUT_REJECTED" and (parse_error is None or canonical_digest_value is not None):
        raise ValueError("INPUT_REJECTED reports require a parse error and no canonical digest")

    candidates = report.get("events")
    if not isinstance(candidates, list) or not candidates or len(candidates) > 20:
        raise ValueError("assessment must retain between one and twenty event candidates")

    normalized = []
    seen_event_ids: set[str] = set()
    evidence_bytes = 0
    for candidate in candidates:
        if not isinstance(candidate, dict) or set(candidate) != {"event_id", "evidence"}:
            raise ValueError("each event candidate must contain exactly event_id and evidence")
        event_id = candidate.get("event_id")
        if not isinstance(event_id, str) or event_id not in EVENT_IDS:
            raise ValueError(f"event ID is outside the E001-E020 classifier scope: {event_id!r}")
        if event_id in seen_event_ids:
            raise ValueError(f"duplicate event candidate: {event_id}")
        seen_event_ids.add(event_id)
        evidence = candidate.get("evidence")
        if not isinstance(evidence, list) or not evidence or len(evidence) > 64:
            raise ValueError(f"{event_id} evidence must contain between one and sixty-four items")
        if any(
            not isinstance(item, str) or not item.strip() or len(item) > 4096
            for item in evidence
        ):
            raise ValueError(f"{event_id} evidence items must be bounded nonempty strings")
        evidence_bytes += sum(len(item.encode("utf-8")) for item in evidence)
        if evidence_bytes > 65536:
            raise ValueError("assessment evidence exceeds the 64 KiB envelope limit")
        normalized.append({
            "occurrence_id": str(uuid4()),
            "event_id": event_id,
            "evidence": list(evidence),
            "input_sha256": digest,
            "classification_status": "CANDIDATE",
        })
    if status == "ASSESSED" and "E001" not in seen_event_ids:
        raise ValueError("ASSESSED reports must include the classifier's E001 valid-input occurrence")
    if status == "INPUT_REJECTED" and (
        len(seen_event_ids) != 1 or not seen_event_ids.issubset({"E009", "E010", "E011", "E012", "E020"})
    ):
        raise ValueError("INPUT_REJECTED reports must contain exactly one parser/encoding failure candidate")

    request_digest = hashlib.sha256(canonical_json({
        "assessment_schema": REPORT_SCHEMA,
        "assessment_status": status,
        "input_sha256": digest,
        "canonical_sha256": canonical_digest_value,
        "parse_error": parse_error,
        "events": report["events"],
        "source_component": source_component,
    }).encode("utf-8")).hexdigest()
    idempotency_digest = (
        hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()
        if idempotency_key is not None else None
    )

    timestamp = occurred_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise ValueError("occurred_at must be a nonempty timestamp")
    history = store.read_events(session_id)
    if idempotency_digest is not None:
        prior = [
            item for item in history
            if item.get("event_type") == "CNF_INPUT_ASSESSMENT_RECORDED"
            and item.get("payload", {}).get("idempotency_key_sha256") == idempotency_digest
        ]
        if len(prior) > 1:
            raise ResearchEventIntegrityError("idempotency key appears more than once in session history")
        if prior:
            if prior[0]["payload"].get("request_digest") != request_digest:
                raise ValueError("idempotency key was already used for different assessment content")
            return prior[0]
    previous = history[-1]["event_digest"] if history else ZERO_DIGEST
    payload = {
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
        "request_digest": request_digest,
    }
    if idempotency_digest is not None:
        payload["idempotency_key_sha256"] = idempotency_digest
    event = {
        "sequence": len(history),
        "event_type": "CNF_INPUT_ASSESSMENT_RECORDED",
        "payload": payload,
        "previous_digest": previous,
    }
    event["event_digest"] = event_digest(event)
    try:
        store.append_event(session_id, event)
    except ResearchEventIntegrityError:
        # A concurrent caller may have committed the same keyed request after
        # our initial read. Resolve that race by reading the authoritative chain.
        if idempotency_digest is None:
            raise
        concurrent = [
            item for item in store.read_events(session_id)
            if item.get("event_type") == "CNF_INPUT_ASSESSMENT_RECORDED"
            and item.get("payload", {}).get("idempotency_key_sha256") == idempotency_digest
        ]
        if len(concurrent) != 1:
            raise
        if concurrent[0]["payload"].get("request_digest") != request_digest:
            raise ValueError("idempotency key was concurrently used for different assessment content")
        return concurrent[0]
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
