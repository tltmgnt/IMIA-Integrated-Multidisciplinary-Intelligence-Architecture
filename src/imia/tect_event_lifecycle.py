"""Durable TECT-X lifecycle projection over the authoritative ResearchEventStore.

The event store is the source of truth. Controller instances are rebuilt from
verified events, so a crash after append cannot leave an unrecorded in-memory
claim transition. Approval authority is delegated to the existing ApprovalRegistry
and host identity callback; this does not establish scientific truth.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from imia.approval_registry import ApprovalRegistry, approval_request_digest
from imia.campaign_evidence_registry import CampaignEvidenceRegistry, canonical_digest
from imia.research_event_store import (
    ZERO_DIGEST,
    ResearchEventStore,
    event_digest,
)
from imia.tect_controller import Controller

PROPOSED_EVENT = "TECT_X_CLAIM_PROPOSED"
TRANSITION_EVENT = "TECT_X_TRANSITION_RECORDED"
AUTHORIZATION_INTENT_EVENT = "TECT_X_TRANSITION_AUTHORIZATION_REQUESTED"
AUTHORIZATION_FAILED_EVENT = "TECT_X_TRANSITION_AUTHORIZATION_FAILED"
REJECTED_EVENT = "TECT_X_TRANSITION_REJECTED"
PROPOSAL_REJECTED_EVENT = "TECT_X_CLAIM_PROPOSAL_REJECTED"
GOVERNED_ACTIONS = frozenset({"supported", "reproduced"})
EVENT_SCOPE_IDS = {
    PROPOSED_EVENT: "M13-TECT-001",
    TRANSITION_EVENT: "M13-TECT-002",
    AUTHORIZATION_INTENT_EVENT: "M13-TECT-003",
    AUTHORIZATION_FAILED_EVENT: "M13-TECT-004",
    REJECTED_EVENT: "M13-TECT-005",
    PROPOSAL_REJECTED_EVENT: "M13-TECT-006",
}
EVENT_SCOPE_IDS = {
    PROPOSED_EVENT: "M13-TECT-001",
    TRANSITION_EVENT: "M13-TECT-002",
    AUTHORIZATION_INTENT_EVENT: "M13-TECT-003",
    AUTHORIZATION_FAILED_EVENT: "M13-TECT-004",
    REJECTED_EVENT: "M13-TECT-005",
    PROPOSAL_REJECTED_EVENT: "M13-TECT-006",
}



def tect_transition_approval_envelope(
    session_id: str,
    claim_id: str,
    action: str,
    *,
    requested_by: str,
    rationale: str,
    evidence_ids: list[str] | tuple[str, ...],
    reproduction_record: str,
    review_request_id: str | None,
    registry_state_digest: str,
    commit_sha: str | None,
    experiment_id: str | None = None,
    input_digest: str | None = None,
    assessment_event_digest: str | None = None,
    candidate_occurrence_ids: list[str] | tuple[str, ...] = (),
) -> dict[str, Any]:
    """Return the exact request envelope that a trusted approver must authorize."""
    return {
        "schema": "imia.tect-x-transition-approval.v1",
        "session_id": session_id,
        "claim_id": claim_id,
        "action": action,
        "requested_by": requested_by,
        "rationale_digest": canonical_digest(rationale),
        "evidence_ids": list(evidence_ids),
        "reproduction_record": reproduction_record,
        "review_request_id": review_request_id,
        "registry_state_digest": registry_state_digest,
        "experiment_id": experiment_id,
        "input_digest": input_digest,
        "assessment_event_digest": assessment_event_digest,
        "candidate_occurrence_ids": list(candidate_occurrence_ids),
        "commit_sha": commit_sha,
    }


def _timestamp(value: str | None) -> str:
    if value is None:
        result = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    elif not isinstance(value, str):
        raise TypeError("occurred_at must be an ISO-8601 string")
    else:
        result = value
    if not result.strip():
        raise ValueError("occurred_at must be a nonempty timestamp")
    try:
        parsed = datetime.fromisoformat(result.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("occurred_at must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("occurred_at must include an explicit UTC offset")
    return result


def _validate_commit_sha(commit_sha: str | None) -> str | None:
    if commit_sha is None:
        return None
    if not isinstance(commit_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", commit_sha):
        raise ValueError("commit_sha must be a lowercase 40-character Git SHA")
    return commit_sha


def _append(store: ResearchEventStore, session_id: str, event_type: str,
            payload: dict[str, Any], occurred_at: str,
            history: list[dict[str, Any]]) -> dict[str, Any]:
    record = {
        "event_id": "UNCLASSIFIED",
        "event_scope_id": EVENT_SCOPE_IDS[event_type],
        "classification_status": "UNCLASSIFIED",
        "investigation_required": True,
        "record_id": str(uuid4()),
        "source_component": "imia.tect-event-lifecycle",
        "previous_state": payload.get("previous_state"),
        "proposed_state": payload.get("proposed_state", "PENDING"),
        "evidence_refs": payload.get("evidence_refs", []),
        "verification_status": "PENDING",
        "severity": "MEDIUM",
        "recovery_action": (
            "Preserve this event; rebuild the TECT projection from verified history. "
            "Do not promote evidence automatically."
        ),
        "governance_decision": "PENDING",
        "commit_sha": payload.get("commit_sha"),
        "curriculum_reference": (
            "research/p-vs-np/eventuality/MODULE_13_DURABLE_E001_E020_LIFECYCLE.md"
        ),
        "artifact_digests": payload.get("artifact_digests", []),
        "supersedes": None,
        **{key: value for key, value in payload.items() if key != "occurred_at"},
    }
    record["occurred_at"] = occurred_at
    record["event_type"] = event_type
    schema_fields = (
        "event_id", "event_scope_id", "classification_status",
        "investigation_required", "event_type", "experiment_id", "claim_id",
        "input_digest", "assessment_event_digest", "candidate_occurrence_ids",
        "occurred_at",
        "source_component", "previous_state", "proposed_state",
        "evidence_refs", "verification_status", "severity",
        "recovery_action", "governance_decision", "commit_sha",
        "curriculum_reference", "record_id", "artifact_digests", "supersedes",
    )
    record["event_record"] = {
        field: record[field]
        for field in schema_fields
        if field in record
    }
    event = {
        "sequence": len(history),
        "event_type": event_type,
        "payload": record,
        "previous_digest": history[-1]["event_digest"] if history else ZERO_DIGEST,
    }
    event["event_digest"] = event_digest(event)
    store.append_event(session_id, event)
    return event


def _replay_history(
    history: list[dict[str, Any]],
    registry: CampaignEvidenceRegistry | None = None,
    approval_registry: ApprovalRegistry | None = None,
    *,
    allow_pending_authorization_intents: bool = False,
) -> Controller:
    """Rebuild TECT state and revalidate governed evidence against its authority."""
    controller = Controller()
    for index, envelope in enumerate(history):
        kind = envelope.get("event_type")
        payload = envelope.get("payload")
        if kind not in {PROPOSED_EVENT, TRANSITION_EVENT}:
            continue
        if not isinstance(payload, dict):
            raise TypeError("TECT event payload must be an object")
        if kind == PROPOSED_EVENT:
            claim_id = payload.get("claim_id")
            statement = payload.get("statement")
            actor = payload.get("actor")
            if (not all(isinstance(item, str) and item.strip()
                        for item in (claim_id, statement, actor))
                    or payload.get("statement_digest") != canonical_digest(statement)):
                raise ValueError("invalid durable TECT proposal event")
            if (payload.get("governance") != "PROPOSAL_ONLY"
                    or payload.get("evidence_promotion") != "NOT_AUTHORIZED"
                    or payload.get("scientific_truth_established") is not False):
                raise ValueError("durable TECT proposal crossed its authority boundary")
            controller.propose(claim_id, statement, actor)
        else:
            claim_id = payload.get("claim_id")
            action = payload.get("action")
            actor = payload.get("actor")
            rationale = payload.get("rationale")
            evidence_ids = payload.get("evidence_ids")
            reproduction = payload.get("reproduction_record", "")
            evidence_digests = payload.get("evidence_digests")
            if (not all(isinstance(item, str) and item.strip()
                        for item in (claim_id, action, actor, rationale))
                    or not isinstance(evidence_ids, list)
                    or any(not isinstance(item, str) or not item.strip()
                           for item in evidence_ids)
                    or len(evidence_ids) != len(set(evidence_ids))
                    or not isinstance(evidence_digests, list)
                    or not isinstance(reproduction, str)
                    or payload.get("governance") != "AUTHORIZED_APPROVAL_CONSUMED"
                    or payload.get("evidence_promotion") != "NOT_AUTHORIZED"
                    or payload.get("scientific_truth_established") is not False):
                raise ValueError("invalid durable TECT transition event")
            if len(evidence_digests) != len(evidence_ids):
                raise ValueError("durable TECT evidence mapping is invalid")
            for evidence_id, mapping in zip(evidence_ids, evidence_digests):
                if (not isinstance(mapping, dict)
                        or mapping.get("evidence_id") != evidence_id
                        or not isinstance(mapping.get("record_digest"), str)
                        or len(mapping["record_digest"]) != 64
                        or any(ch not in "0123456789abcdef" for ch in mapping["record_digest"])):
                    raise ValueError("durable TECT evidence mapping is invalid")
            if action in GOVERNED_ACTIONS:
                request_id = payload.get("review_request_id")
                requests = [
                    prior.get("payload", {})
                    for prior in history[:index]
                    if prior.get("event_type") == "CNF_EVIDENCE_REVIEW_REQUESTED"
                    and prior.get("payload", {}).get("review_request_id") == request_id
                ]
                if len(requests) != 1 or requests[0].get("claim_id") != claim_id:
                    raise ValueError("durable TECT transition lacks a matching review request")
                review = requests[0]
                assessment_id = review.get("assessment_id")
                assessment_events = [
                    prior for prior in history[:index]
                    if prior.get("event_type") == "CNF_INPUT_ASSESSMENT_RECORDED"
                    and prior.get("payload", {}).get("assessment_id") == assessment_id
                ]
                if len(assessment_events) != 1:
                    raise ValueError("durable TECT review lacks one prior input assessment")
                assessment_event = assessment_events[0]
                assessment = assessment_event["payload"]
                input_digest = assessment.get("input_sha256")
                assessment_event_digest = assessment_event.get("event_digest")
                available_occurrences = {
                    item.get("occurrence_id")
                    for item in assessment.get("candidate_occurrences", [])
                    if isinstance(item, dict)
                }
                candidate_occurrence_ids = review.get("candidate_occurrence_ids")
                if (
                    review.get("assessment_event_digest") != assessment_event_digest
                    or assessment.get("candidate_only") is not True
                    or assessment.get("evidence_promotion") != "NOT_AUTHORIZED"
                    or not isinstance(input_digest, str)
                    or not re.fullmatch(r"[0-9a-f]{64}", input_digest)
                    or not isinstance(candidate_occurrence_ids, list)
                    or not candidate_occurrence_ids
                    or any(not isinstance(item, str) or item not in available_occurrences
                           for item in candidate_occurrence_ids)
                    or len(candidate_occurrence_ids) != len(set(candidate_occurrence_ids))
                    or payload.get("experiment_id") != assessment_id
                    or payload.get("input_digest") != input_digest
                    or payload.get("assessment_event_digest") != assessment_event_digest
                    or payload.get("candidate_occurrence_ids") != candidate_occurrence_ids
                ):
                    raise ValueError("durable TECT transition input provenance is invalid")
                reviewed = {
                    item.get("evidence_id"): item.get("record_digest")
                    for item in requests[0].get("registered_evidence", [])
                    if isinstance(item, dict)
                }
                if any(reviewed.get(item["evidence_id"]) != item["record_digest"]
                       for item in evidence_digests):
                    raise ValueError("durable TECT evidence is outside the review request")
                if registry is None:
                    raise ValueError(
                        "CampaignEvidenceRegistry is required to replay governed transitions"
                    )
                claims = [
                    claim for claim in registry.proof_registry.claims
                    if claim.id == claim_id
                ]
                if len(claims) != 1:
                    raise ValueError("governed transition claim is absent from current registry")
                if payload.get("claim_statement_digest") != canonical_digest(
                    claims[0].statement
                ):
                    raise ValueError("claim statement changed since the review request")
                for mapping in evidence_digests:
                    record = registry.resolve_evidence(mapping["evidence_id"])
                    if record.validate() or record.digest() != mapping["record_digest"]:
                        raise ValueError(
                            "registered evidence changed since the durable TECT decision"
                        )
                if payload.get("registry_state_digest") != canonical_digest(
                    registry.to_dict()
                ):
                    raise ValueError("CampaignEvidenceRegistry snapshot changed")
                if action == "reproduced":
                    run_id = reproduction
                    campaign = registry.campaigns.get(run_id)
                    if campaign is None or campaign.claim_id != claim_id:
                        raise ValueError(
                            "reproduction must resolve to a campaign for this claim"
                        )
                    result = registry.validate_campaign(campaign)
                    if not result.valid:
                        raise ValueError(
                            "campaign reproduction is invalid: " + "; ".join(result.errors)
                        )
                    if not set(evidence_ids).issubset(set(campaign.evidence_ids)):
                        raise ValueError(
                            "campaign reproduction does not cover transition evidence"
                        )
                    if (
                        campaign.configuration.get("input_digest") != input_digest
                        or campaign.reproduction.input_digest != input_digest
                    ):
                        raise ValueError(
                            "campaign and independent reproduction must both bind the exact input digest"
                        )
            if registry is None:
                raise ValueError(
                    "CampaignEvidenceRegistry is required to replay TECT transitions"
                )
            if payload.get("registry_state_digest") != canonical_digest(registry.to_dict()):
                raise ValueError("CampaignEvidenceRegistry snapshot changed")
            approval_id = payload.get("approval_id")
            prior_intents = [
                prior.get("payload", {})
                for prior in history[:index]
                if prior.get("event_type") == AUTHORIZATION_INTENT_EVENT
                and prior.get("payload", {}).get("approval_id") == approval_id
            ]
            if len(prior_intents) != 1:
                raise ValueError(
                    "durable TECT transition requires exactly one prior authorization intent"
                )
            intent = prior_intents[0]
            intent_snapshot = intent.get("approval_registry_recovery_snapshot")
            if (
                intent.get("approval_request_digest") != payload.get("approval_request_digest")
                or intent.get("claim_id") != claim_id
                or intent.get("action") != action
                or intent.get("requested_by") != payload.get("requested_by")
                or intent.get("commit_sha") != payload.get("commit_sha")
                or intent.get("registry_state_digest") != payload.get("registry_state_digest")
                or intent.get("evidence_ids") != evidence_ids
                or intent.get("reproduction_record") != reproduction
                or intent.get("review_request_id") != payload.get("review_request_id")
                or intent.get("experiment_id") != payload.get("experiment_id")
                or intent.get("input_digest") != payload.get("input_digest")
                or intent.get("assessment_event_digest") != payload.get("assessment_event_digest")
                or intent.get("candidate_occurrence_ids") != payload.get("candidate_occurrence_ids")
                or intent.get("approval_request") != payload.get("approval_request")
                or not isinstance(intent_snapshot, dict)
                or intent.get("approval_registry_snapshot_digest")
                != canonical_digest(intent_snapshot)
            ):
                raise ValueError("durable TECT transition does not match its authorization intent")
            approval_request = payload.get("approval_request")
            if intent.get("approval_request") != approval_request:
                raise ValueError("durable TECT approval request differs from its intent")
            stored_approval_snapshot = payload.get("approval_record_snapshot")
            stored_registry_snapshot = payload.get("approval_registry_recovery_snapshot")
            if (not isinstance(stored_approval_snapshot, dict)
                    or payload.get("approval_record_snapshot_digest")
                    != canonical_digest(stored_approval_snapshot)
                    or not isinstance(stored_registry_snapshot, dict)
                    or payload.get("approval_registry_snapshot_digest")
                    != canonical_digest(stored_registry_snapshot)):
                raise ValueError("durable TECT approval snapshot is missing or corrupt")
            if (
                not isinstance(approval_request, dict)
                or approval_request_digest(approval_request)
                != payload.get("approval_request_digest")
                or approval_request.get("claim_id") != claim_id
                or approval_request.get("action") != action
                or approval_request.get("evidence_ids") != evidence_ids
                or approval_request.get("reproduction_record") != reproduction
                or approval_request.get("review_request_id") != payload.get("review_request_id")
                or approval_request.get("experiment_id") != payload.get("experiment_id")
                or approval_request.get("input_digest") != payload.get("input_digest")
                or approval_request.get("assessment_event_digest") != payload.get("assessment_event_digest")
                or approval_request.get("candidate_occurrence_ids") != payload.get("candidate_occurrence_ids")
                or approval_request.get("registry_state_digest")
                != payload.get("registry_state_digest")
                or approval_request.get("rationale_digest") != canonical_digest(rationale)
                or approval_request.get("requested_by") != payload.get("requested_by")
                or approval_request.get("session_id") != payload.get("session_id")
                or approval_request.get("commit_sha") != payload.get("commit_sha")
                or payload.get("approval_audit_valid") is not True
                or not isinstance(payload.get("commit_sha"), str)
                or not re.fullmatch(r"[0-9a-f]{40}", payload["commit_sha"])
            ):
                raise ValueError("durable TECT approval request does not bind the recorded decision")
            if approval_registry is None or not approval_registry.audit_is_valid():
                raise ValueError(
                    "verified ApprovalRegistry is required to replay TECT transitions"
                )
            try:
                historical_approvals = approval_registry.restore_verified_snapshot(
                    stored_registry_snapshot
                )
                historical_approval = historical_approvals.record_snapshot(approval_id)
                approval = approval_registry.record_snapshot(approval_id)
            except (KeyError, ValueError) as exc:
                raise ValueError("durable TECT approval snapshot or record does not resolve") from exc
            current_snapshot = approval_registry.recovery_snapshot()
            historical_events = stored_registry_snapshot.get("events")
            current_events = current_snapshot.get("events")
            if (
                not isinstance(historical_events, list)
                or not isinstance(current_events, list)
                or current_events[:len(historical_events)] != historical_events
            ):
                raise ValueError("historical ApprovalRegistry snapshot is not a prefix of current history")
            if (
                canonical_digest(historical_approval) != canonical_digest(stored_approval_snapshot)
                or canonical_digest(approval) != canonical_digest(stored_approval_snapshot)
            ):
                raise ValueError("ApprovalRegistry record snapshot does not match durable TECT event")
            if (
                approval.get("status") != "CONSUMED"
                or approval.get("request_digest") != payload.get("approval_request_digest")
                or approval.get("approver_id") != actor
                or approval.get("signature") != payload.get("approval_signature")
                or approval.get("consumed_at") != payload.get("approval_consumed_at")
            ):
                raise ValueError("durable TECT approval is absent, stale, or mismatched")
            controller.transition(
                claim_id, action, actor, rationale, evidence_ids, reproduction
            )

    for failure_index, failure_event in enumerate(history):
        if failure_event.get("event_type") != AUTHORIZATION_FAILED_EVENT:
            continue
        failure = failure_event.get("payload")
        if not isinstance(failure, dict):
            raise TypeError("TECT authorization failure payload must be an object")
        approval_id = failure.get("approval_id")
        prior_intents = [
            event.get("payload", {})
            for event in history[:failure_index]
            if event.get("event_type") == AUTHORIZATION_INTENT_EVENT
            and event.get("payload", {}).get("approval_id") == approval_id
        ]
        snapshot = failure.get("approval_registry_recovery_snapshot")
        if (
            len(prior_intents) != 1
            or failure.get("approval_request_digest")
            != prior_intents[0].get("approval_request_digest")
            or failure.get("claim_id") != prior_intents[0].get("claim_id")
            or failure.get("experiment_id") != prior_intents[0].get("experiment_id")
            or failure.get("input_digest") != prior_intents[0].get("input_digest")
            or failure.get("assessment_event_digest")
            != prior_intents[0].get("assessment_event_digest")
            or failure.get("candidate_occurrence_ids")
            != prior_intents[0].get("candidate_occurrence_ids")
            or failure.get("commit_sha") != prior_intents[0].get("commit_sha")
            or failure.get("supersedes") != prior_intents[0].get("record_id")
            or not isinstance(snapshot, dict)
            or failure.get("approval_registry_snapshot_digest") != canonical_digest(snapshot)
        ):
            raise ValueError("TECT authorization failure lacks a matching durable intent/snapshot")
        if approval_registry is None or not approval_registry.audit_is_valid():
            raise ValueError("ApprovalRegistry is required to verify a TECT authorization failure")
        try:
            historical = approval_registry.restore_verified_snapshot(snapshot)
            historical_record = historical.record_snapshot(approval_id)
            current_record = approval_registry.record_snapshot(approval_id)
        except (KeyError, ValueError) as exc:
            raise ValueError("TECT authorization failure approval snapshot is invalid") from exc
        if historical_record != current_record:
            raise ValueError("TECT authorization failure differs from current approval state")

    completed_approvals = {
        item.get("payload", {}).get("approval_id")
        for item in history
        if item.get("event_type") in {
            TRANSITION_EVENT, AUTHORIZATION_FAILED_EVENT
        }
    }
    pending_intents = [
        item.get("payload", {})
        for item in history
        if item.get("event_type") == AUTHORIZATION_INTENT_EVENT
        and item.get("payload", {}).get("approval_id") not in completed_approvals
    ]
    for intent in pending_intents:
        if approval_registry is None:
            raise ValueError(
                "ApprovalRegistry is required to resolve a pending TECT authorization intent"
            )
        try:
            pending = approval_registry.record_snapshot(intent.get("approval_id"))
        except KeyError as exc:
            raise ValueError("pending TECT authorization approval is missing") from exc
        if pending.get("status") != "ISSUED":
            raise PermissionError(
                "pending TECT authorization has a terminal approval without a committed "
                "transition; manual recovery is required and the approval will not be reused"
            )
        if not allow_pending_authorization_intents:
            raise ValueError(
                "pending TECT authorization intent requires recovery before controller replay"
            )
    return controller


def replay_tect_controller(
    store: ResearchEventStore,
    session_id: str,
    registry: CampaignEvidenceRegistry | None = None,
    approval_registry: ApprovalRegistry | None = None,
) -> Controller:
    """Rebuild TECT state exclusively from the verified durable session history."""
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be the existing ResearchEventStore")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id is required")
    return _replay_history(store.read_events(session_id), registry, approval_registry)


def restore_approval_registry_from_session(
    store: ResearchEventStore,
    session_id: str,
    *,
    signing_key: bytes,
    authorize_approver: Any,
    clock: Any = None,
) -> ApprovalRegistry:
    """Restore the latest signed approval state persisted in the session journal."""
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be the existing ResearchEventStore")
    history = store.read_events(session_id)
    snapshots = [
        event.get("payload", {}).get("approval_registry_recovery_snapshot")
        for event in history
        if event.get("event_type") in {
            AUTHORIZATION_INTENT_EVENT, AUTHORIZATION_FAILED_EVENT, TRANSITION_EVENT,
            REJECTED_EVENT,
        }
    ]
    snapshots = [item for item in snapshots if isinstance(item, dict)]
    previous_events: list[dict[str, Any]] = []
    restored = None
    for snapshot in snapshots:
        events = snapshot.get("events")
        if not isinstance(events, list) or events[:len(previous_events)] != previous_events:
            raise ValueError("approval registry snapshots are not an append-only sequence")
        options = {} if clock is None else {"clock": clock}
        restored = ApprovalRegistry.from_recovery_snapshot(
            snapshot, signing_key=signing_key,
            authorize_approver=authorize_approver, **options,
        )
        previous_events = events
    if restored is not None:
        return restored
    options = {} if clock is None else {"clock": clock}
    return ApprovalRegistry(
        signing_key=signing_key, authorize_approver=authorize_approver, **options,
    )


def recover_pending_tect_transitions(
    store: ResearchEventStore,
    session_id: str,
    registry: CampaignEvidenceRegistry,
    *,
    signing_key: bytes,
    authorize_approver: Any,
    clock: Any = None,
) -> list[dict[str, Any]]:
    """Complete authorized intents left pending by interruption before final append."""
    approvals = restore_approval_registry_from_session(
        store, session_id, signing_key=signing_key,
        authorize_approver=authorize_approver, clock=clock,
    )
    history = store.read_events(session_id)
    completed = {
        event.get("payload", {}).get("approval_id")
        for event in history if event.get("event_type") == TRANSITION_EVENT
    }
    failed = {
        event.get("payload", {}).get("approval_id")
        for event in history if event.get("event_type") == AUTHORIZATION_FAILED_EVENT
    }
    intents = [
        event for event in history
        if event.get("event_type") == AUTHORIZATION_INTENT_EVENT
        and event.get("payload", {}).get("approval_id") not in completed | failed
    ]
    recovered = []
    for intent_event in intents:
        payload = intent_event.get("payload", {})
        approval = approvals.record_snapshot(payload["approval_id"])
        if approval.get("status") != "ISSUED":
            raise PermissionError(
                "pending TECT intent has a terminal approval; manual review and a new "
                "independent approval are required. The existing approval will not be reused."
            )
        event, _ = record_durable_transition(
            store, session_id, registry, payload["claim_id"], payload["action"],
            actor=payload["requested_by"], rationale=payload["rationale"],
            evidence_ids=payload["evidence_ids"],
            reproduction_record=payload["reproduction_record"],
            review_request_id=payload.get("review_request_id"),
            occurred_at=payload.get("occurred_at"),
            commit_sha=payload["commit_sha"],
            approval_registry=approvals, approval_id=payload["approval_id"],
            allow_pending_authorization_intents=True,
        )
        recovered.append(event)
    return recovered


def _propose_durable_claim(
    store: ResearchEventStore,
    session_id: str,
    registry: CampaignEvidenceRegistry,
    claim_id: str,
    *,
    actor: str,
    rationale: str,
    occurred_at: str | None = None,
    commit_sha: str | None = None,
    approval_registry: ApprovalRegistry | None = None,
) -> tuple[dict[str, Any], Controller]:
    """Persist a proposal for exactly one registered proof claim; no promotion."""
    if not isinstance(registry, CampaignEvidenceRegistry):
        raise TypeError("registry must be the existing CampaignEvidenceRegistry")
    commit_sha = _validate_commit_sha(commit_sha)
    if commit_sha is None:
        raise ValueError("exact commit_sha is required for a durable TECT proposal")
    if registry.proof_registry.validate():
        raise ValueError("proof registry must validate before TECT proposal")
    matches = [claim for claim in registry.proof_registry.claims if claim.id == claim_id]
    if len(matches) != 1:
        raise KeyError(f"claim must resolve exactly once: {claim_id}")
    if not isinstance(actor, str) or not actor.strip():
        raise ValueError("actor is required")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError("rationale is required")
    history = store.read_events(session_id)
    current = _replay_history(history, registry, approval_registry)
    # Preflight against the same snapshot that determines the append sequence.
    current.propose(claim_id, matches[0].statement, actor)
    timestamp = _timestamp(occurred_at)
    event = _append(store, session_id, PROPOSED_EVENT, {
        "claim_id": claim_id,
        "statement": matches[0].statement,
        "statement_digest": canonical_digest(matches[0].statement),
        "actor": actor,
        "rationale": rationale,
        "governance": "PROPOSAL_ONLY",
        "evidence_promotion": "NOT_AUTHORIZED",
        "scientific_truth_established": False,
        "previous_state": None,
        "proposed_state": "PROPOSED",
        "evidence_refs": [],
        "artifact_digests": [],
        "commit_sha": commit_sha,
    }, timestamp, history)
    return event, replay_tect_controller(store, session_id, registry, approval_registry)


def _resolve_claim_evidence(
    registry: CampaignEvidenceRegistry, claim_id: str, evidence_ids: list[str]
) -> list[dict[str, str]]:
    if registry.proof_registry.validate():
        raise ValueError("proof registry must validate before TECT transition")
    claims = [claim for claim in registry.proof_registry.claims if claim.id == claim_id]
    if len(claims) != 1:
        raise KeyError(f"claim must resolve exactly once: {claim_id}")
    if not isinstance(evidence_ids, list) or any(
        not isinstance(item, str) or not item.strip() for item in evidence_ids
    ):
        raise ValueError("evidence_ids must be a list of nonempty strings")
    if len(evidence_ids) != len(set(evidence_ids)):
        raise ValueError("duplicate evidence IDs are not allowed")
    linked = set(claims[0].evidence_ids)
    resolved = []
    for evidence_id in evidence_ids:
        if evidence_id not in linked:
            raise ValueError(f"evidence is not linked to claim: {evidence_id}")
        record = registry.resolve_evidence(evidence_id)
        errors = record.validate()
        if errors:
            raise ValueError(f"invalid evidence {evidence_id}: " + "; ".join(errors))
        resolved.append({"evidence_id": evidence_id, "record_digest": record.digest()})
    return resolved


def _record_durable_transition(
    store: ResearchEventStore,
    session_id: str,
    registry: CampaignEvidenceRegistry,
    claim_id: str,
    action: str,
    *,
    actor: str,
    rationale: str,
    evidence_ids: list[str] | tuple[str, ...] = (),
    reproduction_record: str = "",
    review_request_id: str | None = None,
    occurred_at: str | None = None,
    commit_sha: str | None = None,
    approval_registry: ApprovalRegistry | None = None,
    approval_id: str | None = None,
    allow_pending_authorization_intents: bool = False,
) -> tuple[dict[str, Any], Controller]:
    """Persist and replay an explicit TECT transition after fail-closed preflight.

    SUPPORTED and REPRODUCED require evidence that resolves in the existing
    CampaignEvidenceRegistry and is linked to the claim, plus a matching
    persisted CNF_EVIDENCE_REVIEW_REQUESTED event. This function does not mutate
    ProofRegistry status or establish scientific truth. The requester label is
    audit metadata; the separate approver is checked by ApprovalRegistry's
    host authorization callback and must differ from the requester.
    """
    if not isinstance(registry, CampaignEvidenceRegistry):
        raise TypeError("registry must be the existing CampaignEvidenceRegistry")
    commit_sha = _validate_commit_sha(commit_sha)
    if not isinstance(approval_registry, ApprovalRegistry):
        raise PermissionError("TECT transition requires the existing ApprovalRegistry")
    if not approval_registry.audit_is_valid():
        raise PermissionError("ApprovalRegistry audit chain failed preflight verification")
    if not isinstance(action, str) or not action.strip():
        raise ValueError("action is required")
    if not isinstance(actor, str) or not actor.strip():
        raise ValueError("actor is required")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError("rationale is required")
    if not isinstance(reproduction_record, str):
        raise TypeError("reproduction_record must be a string")
    if not isinstance(evidence_ids, (list, tuple)):
        raise TypeError("evidence_ids must be a list or tuple")
    selected = list(evidence_ids)
    resolved = _resolve_claim_evidence(registry, claim_id, selected)
    if action in GOVERNED_ACTIONS and not selected:
        raise ValueError(f"{action} requires resolved evidence")
    if action == "reproduced":
        campaign = registry.campaigns.get(reproduction_record)
        if campaign is None or campaign.claim_id != claim_id:
            raise ValueError("reproduction_record must identify a registered campaign for this claim")
        reproduction_validation = registry.validate_campaign(campaign)
        if not reproduction_validation.valid:
            raise ValueError(
                "campaign reproduction is invalid: "
                + "; ".join(reproduction_validation.errors)
            )
        if not set(selected).issubset(set(campaign.evidence_ids)):
            raise ValueError("campaign reproduction does not cover transition evidence")

    history = store.read_events(session_id)
    current = _replay_history(
        history, registry, approval_registry,
        allow_pending_authorization_intents=allow_pending_authorization_intents,
    )
    matching_reviews = []
    experiment_id = None
    input_digest = None
    assessment_event_digest = None
    candidate_occurrence_ids: list[str] = []
    if action in GOVERNED_ACTIONS:
        if not isinstance(review_request_id, str) or not review_request_id.strip():
            raise ValueError("supported/reproduced transitions require review_request_id")
        matching_reviews = [
            item for item in history
            if item.get("event_type") == "CNF_EVIDENCE_REVIEW_REQUESTED"
            and item.get("payload", {}).get("review_request_id") == review_request_id
        ]
        if len(matching_reviews) != 1:
            raise KeyError("review request must resolve exactly once in this session")
        review = matching_reviews[0]["payload"]
        if review.get("claim_id") != claim_id:
            raise ValueError("review request claim does not match transition claim")
        experiment_id = review.get("assessment_id")
        assessment_events = [
            item for item in history
            if item.get("event_type") == "CNF_INPUT_ASSESSMENT_RECORDED"
            and item.get("payload", {}).get("assessment_id") == experiment_id
        ]
        if len(assessment_events) != 1:
            raise ValueError("review request must bind exactly one prior input assessment")
        assessment_event = assessment_events[0]
        assessment = assessment_event["payload"]
        assessment_event_digest = assessment_event.get("event_digest")
        input_digest = assessment.get("input_sha256")
        available_occurrences = {
            item.get("occurrence_id")
            for item in assessment.get("candidate_occurrences", [])
            if isinstance(item, dict)
        }
        candidate_occurrence_ids = review.get("candidate_occurrence_ids")
        if (
            review.get("assessment_event_digest") != assessment_event_digest
            or assessment.get("candidate_only") is not True
            or assessment.get("evidence_promotion") != "NOT_AUTHORIZED"
            or not isinstance(input_digest, str)
            or not re.fullmatch(r"[0-9a-f]{64}", input_digest)
            or not isinstance(candidate_occurrence_ids, list)
            or not candidate_occurrence_ids
            or any(not isinstance(item, str) or item not in available_occurrences
                   for item in candidate_occurrence_ids)
            or len(candidate_occurrence_ids) != len(set(candidate_occurrence_ids))
        ):
            raise ValueError("input assessment or candidate occurrence binding is invalid")
        if action == "reproduced":
            campaign = registry.campaigns.get(reproduction_record)
            if (
                campaign is None
                or campaign.claim_id != claim_id
                or campaign.configuration.get("input_digest") != input_digest
                or campaign.reproduction.input_digest != input_digest
            ):
                raise ValueError(
                    "campaign reproduction is not bound to the exact input digest"
                )
        claim = next(
            item for item in registry.proof_registry.claims if item.id == claim_id
        )
        if review.get("claim_statement_digest") != canonical_digest(claim.statement):
            raise ValueError("claim statement changed since the review request")
        if review.get("registry_state_digest") != canonical_digest(registry.to_dict()):
            raise ValueError("CampaignEvidenceRegistry snapshot changed since review")
        review_evidence = {
            item.get("evidence_id"): item.get("record_digest")
            for item in review.get("registered_evidence", [])
            if isinstance(item, dict)
        }
        if any(review_evidence.get(item["evidence_id"]) != item["record_digest"]
               for item in resolved):
            raise ValueError("transition evidence is not covered by the persisted review request")

    if commit_sha is None:
        raise ValueError("exact commit_sha is required for an authorized TECT transition")
    if not isinstance(approval_id, str) or not approval_id.strip():
        raise PermissionError("TECT transition requires a one-time approval_id")
    approval_request = tect_transition_approval_envelope(
        session_id,
        claim_id,
        action,
        requested_by=actor,
        rationale=rationale,
        evidence_ids=selected,
        reproduction_record=reproduction_record,
        review_request_id=review_request_id,
        registry_state_digest=canonical_digest(registry.to_dict()),
        commit_sha=commit_sha,
        experiment_id=experiment_id,
        input_digest=input_digest,
        assessment_event_digest=assessment_event_digest,
        candidate_occurrence_ids=candidate_occurrence_ids,
    )
    expected_approval_digest = approval_request_digest(approval_request)
    if not approval_registry.audit_is_valid():
        raise PermissionError("ApprovalRegistry audit chain failed before authorization intent")
    try:
        pending_approval = approval_registry.record_snapshot(approval_id)
    except KeyError as exc:
        raise PermissionError("TECT approval does not resolve") from exc
    if (
        pending_approval.get("status") != "ISSUED"
        or pending_approval.get("request_digest") != expected_approval_digest
        or pending_approval.get("approver_id") == actor
    ):
        raise PermissionError("TECT approval is stale, mismatched, or not independent")
    authorized_actor = pending_approval["approver_id"]
    previous_state = current.claim(claim_id)["status"]
    current.transition(
        claim_id, action, authorized_actor, rationale, selected, reproduction_record
    )
    timestamp = _timestamp(occurred_at)
    intents = [
        item for item in history
        if item.get("event_type") == AUTHORIZATION_INTENT_EVENT
        and item.get("payload", {}).get("approval_id") == approval_id
    ]
    completed = [
        item for item in history
        if item.get("event_type") == TRANSITION_EVENT
        and item.get("payload", {}).get("approval_id") == approval_id
    ]
    if completed:
        raise ValueError("approval has already been committed to a TECT transition")
    if len(intents) > 1:
        raise ValueError("duplicate durable authorization intents exist")
    intent_record_id = None
    if intents:
        intent = intents[0]["payload"]
        intent_record_id = intent.get("record_id")
        intent_snapshot = intent.get("approval_registry_recovery_snapshot")
        if (
            intent.get("approval_request_digest") != expected_approval_digest
            or intent.get("approval_request") != approval_request
            or intent.get("claim_id") != claim_id
            or intent.get("action") != action
            or intent.get("requested_by") != actor
            or intent.get("commit_sha") != commit_sha
            or intent.get("experiment_id") != experiment_id
            or intent.get("input_digest") != input_digest
            or intent.get("assessment_event_digest") != assessment_event_digest
            or intent.get("candidate_occurrence_ids") != candidate_occurrence_ids
            or not isinstance(intent_snapshot, dict)
            or intent.get("approval_registry_snapshot_digest") != canonical_digest(intent_snapshot)
        ):
            raise ValueError("pending authorization intent does not match the requested transition")
        try:
            intent_registry = approval_registry.restore_verified_snapshot(intent_snapshot)
            intent_approval = intent_registry.record_snapshot(approval_id)
            current_approval = approval_registry.record_snapshot(approval_id)
        except (KeyError, ValueError) as exc:
            raise ValueError("pending authorization intent approval cannot be restored") from exc
        current_snapshot = approval_registry.recovery_snapshot()
        intent_events = intent_snapshot.get("events", [])
        current_events = current_snapshot.get("events", [])
        if current_events[:len(intent_events)] != intent_events:
            raise ValueError("authorization intent snapshot is not a prefix of current approval history")
        if current_approval != intent_approval:
            raise ValueError("restored approval record differs from its durable authorization intent")
    else:
        issued_snapshot = approval_registry.recovery_snapshot()
        intent_event = _append(store, session_id, AUTHORIZATION_INTENT_EVENT, {
            "approval_id": approval_id,
            "approval_request_digest": expected_approval_digest,
            "approval_request": approval_request,
            "approval_registry_recovery_snapshot": issued_snapshot,
            "approval_registry_snapshot_digest": canonical_digest(issued_snapshot),
            "claim_id": claim_id,
            "action": action,
            "requested_by": actor,
            "rationale": rationale,
            "evidence_ids": selected,
            "reproduction_record": reproduction_record,
            "review_request_id": review_request_id,
            "experiment_id": experiment_id,
            "input_digest": input_digest,
            "assessment_event_digest": assessment_event_digest,
            "candidate_occurrence_ids": candidate_occurrence_ids,
            "registry_state_digest": canonical_digest(registry.to_dict()),
            "commit_sha": commit_sha,
            "previous_state": previous_state,
            "proposed_state": action.upper(),
            "governance": "AUTHORIZATION_PENDING",
            "governance_decision": "PENDING",
            "evidence_promotion": "NOT_AUTHORIZED",
            "scientific_truth_established": False,
            "evidence_refs": selected,
            "artifact_digests": [item["record_digest"] for item in resolved],
        }, timestamp, history)
        intent_record_id = intent_event["payload"]["record_id"]
        history = store.read_events(session_id)
    consumed = approval_registry.consume(
        approval_id,
        request_digest=expected_approval_digest,
        consumer_id="imia-tect-event-lifecycle",
    )
    if consumed.get("allowed") is not True:
        current_approval = approval_registry.record_snapshot(approval_id)
        if current_approval.get("status") == "CONSUMED":
            raise PermissionError(
                "approval was consumed by a concurrent attempt; reconcile its intent"
            )
        failed_snapshot = approval_registry.recovery_snapshot()
        failed_history = store.read_events(session_id)
        _append(store, session_id, AUTHORIZATION_FAILED_EVENT, {
            "approval_id": approval_id,
            "approval_request_digest": expected_approval_digest,
            "claim_id": claim_id,
            "experiment_id": experiment_id,
            "input_digest": input_digest,
            "assessment_event_digest": assessment_event_digest,
            "candidate_occurrence_ids": candidate_occurrence_ids,
            "evidence_refs": selected,
            "artifact_digests": [item["record_digest"] for item in resolved],
            "reproduction_record": reproduction_record,
            "review_request_id": review_request_id,
            "approval_registry_recovery_snapshot": failed_snapshot,
            "approval_registry_snapshot_digest": canonical_digest(failed_snapshot),
            "decision": consumed.get("decision", "UNKNOWN"),
            "governance": "AUTHORIZATION_FAILED",
            "governance_decision": "DEFER",
            "verification_status": "FAILED",
            "severity": "HIGH",
            "previous_state": previous_state,
            "proposed_state": "BLOCKED",
            "recovery_action": "Do not reuse this approval; issue a new independently authorized request.",
            "supersedes": intent_record_id,
            "commit_sha": commit_sha,
        }, timestamp, failed_history)
        raise PermissionError(
            "TECT approval could not be consumed: " + consumed.get("decision", "UNKNOWN")
        )
    approval_snapshot = approval_registry.record_snapshot(approval_id)
    if not approval_registry.audit_is_valid():
        raise PermissionError("TECT approval audit chain failed verification")
    approval_recovery_snapshot = approval_registry.recovery_snapshot()
    history = store.read_events(session_id)
    event = _append(store, session_id, TRANSITION_EVENT, {
        "claim_id": claim_id,
        "action": action,
        "actor": authorized_actor,
        "requested_by": actor,
        "approval_id": approval_id,
        "approval_request_digest": expected_approval_digest,
        "approval_request": approval_request,
        "approval_signature": approval_snapshot["signature"],
        "approval_consumed_at": approval_snapshot["consumed_at"],
        "approval_record_snapshot": approval_snapshot,
        "approval_record_snapshot_digest": canonical_digest(approval_snapshot),
        "approval_audit_valid": True,
        "approval_registry_recovery_snapshot": approval_recovery_snapshot,
        "approval_registry_snapshot_digest": canonical_digest(approval_recovery_snapshot),
        "session_id": session_id,
        "rationale": rationale,
        "evidence_ids": selected,
        "evidence_digests": resolved,
        "reproduction_record": reproduction_record,
        "review_request_id": review_request_id,
        "experiment_id": experiment_id,
        "input_digest": input_digest,
        "assessment_event_digest": assessment_event_digest,
        "candidate_occurrence_ids": candidate_occurrence_ids,
        "governance": "AUTHORIZED_APPROVAL_CONSUMED",
        "governance_decision": "ACCEPT",
        "evidence_promotion": "NOT_AUTHORIZED",
        "scientific_truth_established": False,
        "claim_statement_digest": canonical_digest(
            next(item for item in registry.proof_registry.claims if item.id == claim_id).statement
        ),
        "registry_state_digest": canonical_digest(registry.to_dict()),
        "previous_state": previous_state,
        "proposed_state": action.upper(),
        "evidence_refs": [
            *selected,
            *([review_request_id] if review_request_id else []),
            *([reproduction_record] if reproduction_record else []),
        ],
        "artifact_digests": [item["record_digest"] for item in resolved],
        "supersedes": intent_record_id,
        "commit_sha": commit_sha,
    }, timestamp, history)
    projection = _replay_history(
        store.read_events(session_id), registry, approval_registry,
        allow_pending_authorization_intents=allow_pending_authorization_intents,
    )
    return event, projection


def record_durable_transition(
    store: ResearchEventStore,
    session_id: str,
    registry: CampaignEvidenceRegistry,
    claim_id: str,
    action: str,
    *,
    actor: str,
    rationale: str,
    evidence_ids: list[str] | tuple[str, ...] = (),
    reproduction_record: str = "",
    review_request_id: str | None = None,
    occurred_at: str | None = None,
    commit_sha: str | None = None,
    approval_registry: ApprovalRegistry | None = None,
    approval_id: str | None = None,
    allow_pending_authorization_intents: bool = False,
) -> tuple[dict[str, Any], Controller]:
    """Record failed transition attempts without mutating the TECT projection."""
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be the existing ResearchEventStore")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id is required")
    # Verify the journal before attempting work. If it is already corrupt or
    # unavailable, no safe append location exists; propagate the integrity error.
    store.read_events(session_id)
    try:
        return _record_durable_transition(
            store, session_id, registry, claim_id, action,
            actor=actor, rationale=rationale, evidence_ids=evidence_ids,
            reproduction_record=reproduction_record,
            review_request_id=review_request_id, occurred_at=occurred_at,
            commit_sha=commit_sha, approval_registry=approval_registry,
            approval_id=approval_id,
            allow_pending_authorization_intents=allow_pending_authorization_intents,
        )
    except Exception as exc:
        # Use a fresh head so a concurrent writer is never overwritten. The
        # failed attempt is a new append-only event, not a rewrite of history.
        history = store.read_events(session_id)
        def safe_text(value: Any) -> str:
            return value if isinstance(value, str) else type(value).__name__

        selected = (
            [item for item in evidence_ids if isinstance(item, str)]
            if isinstance(evidence_ids, (list, tuple)) else []
        )
        request_digest = canonical_digest({
            "session_id": session_id,
            "claim_id": safe_text(claim_id),
            "action": safe_text(action),
            "actor": safe_text(actor),
            "rationale_digest": canonical_digest(safe_text(rationale)),
            "evidence_ids": selected,
            "review_request_id": safe_text(review_request_id),
            "reproduction_record": safe_text(reproduction_record),
            "approval_id": safe_text(approval_id),
            "commit_sha": commit_sha if isinstance(commit_sha, str) else None,
        })
        related_intents = [
            item.get("payload", {})
            for item in history
            if item.get("event_type") == AUTHORIZATION_INTENT_EVENT
            and item.get("payload", {}).get("approval_id") == approval_id
        ]
        related_intent = related_intents[-1] if related_intents else {}
        supersedes = related_intent.get("record_id")
        approval_record = None
        approval_recovery_snapshot = None
        if isinstance(approval_registry, ApprovalRegistry) and isinstance(approval_id, str):
            try:
                approval_record = approval_registry.record_snapshot(approval_id)
                approval_recovery_snapshot = approval_registry.recovery_snapshot()
            except KeyError:
                approval_record = None
        try:
            _append(store, session_id, REJECTED_EVENT, {
                "claim_id": safe_text(claim_id),
                "attempted_action": safe_text(action),
                "requested_by": safe_text(actor),
                "request_digest": request_digest,
                "rejection_type": type(exc).__name__,
                "rejection_reason": str(exc)[:1000],
                "approval_id": safe_text(approval_id),
                "experiment_id": related_intent.get("experiment_id"),
                "input_digest": related_intent.get("input_digest"),
                "assessment_event_digest": related_intent.get("assessment_event_digest"),
                "candidate_occurrence_ids": related_intent.get("candidate_occurrence_ids", []),
                "approval_record_snapshot": approval_record,
                "approval_record_snapshot_digest": (
                    canonical_digest(approval_record) if approval_record is not None else None
                ),
                "approval_registry_recovery_snapshot": approval_recovery_snapshot,
                "approval_registry_snapshot_digest": (
                    canonical_digest(approval_recovery_snapshot)
                    if approval_recovery_snapshot is not None else None
                ),
                "supersedes": supersedes,
                "governance": "TRANSITION_REJECTED",
                "governance_decision": "DEFER",
                "verification_status": "FAILED",
                "severity": "HIGH",
                "previous_state": related_intent.get("previous_state"),
                "proposed_state": "BLOCKED",
                "evidence_refs": related_intent.get("evidence_refs", selected),
                "artifact_digests": related_intent.get("artifact_digests", []),
                "evidence_promotion": "NOT_AUTHORIZED",
                "scientific_truth_established": False,
                "commit_sha": commit_sha if isinstance(commit_sha, str)
                    and re.fullmatch(r"[0-9a-f]{40}", commit_sha) else None,
            }, _timestamp(None), history)
        except Exception as persistence_error:
            raise RuntimeError(
                "transition failed and its rejection event could not be persisted"
            ) from persistence_error
        raise




def propose_durable_claim(
    store: ResearchEventStore,
    session_id: str,
    registry: CampaignEvidenceRegistry,
    claim_id: str,
    *,
    actor: str,
    rationale: str,
    occurred_at: str | None = None,
    commit_sha: str | None = None,
    approval_registry: ApprovalRegistry | None = None,
) -> tuple[dict[str, Any], Controller]:
    """Persist failed proposal attempts without creating a TECT claim state."""
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be the existing ResearchEventStore")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id is required")
    store.read_events(session_id)
    try:
        return _propose_durable_claim(
            store, session_id, registry, claim_id, actor=actor,
            rationale=rationale, occurred_at=occurred_at,
            commit_sha=commit_sha, approval_registry=approval_registry,
        )
    except Exception as exc:
        history = store.read_events(session_id)

        def safe_text(value: Any) -> str:
            return value if isinstance(value, str) else type(value).__name__

        request_digest = canonical_digest({
            "session_id": session_id,
            "claim_id": safe_text(claim_id),
            "actor": safe_text(actor),
            "rationale_digest": canonical_digest(safe_text(rationale)),
            "commit_sha": commit_sha if isinstance(commit_sha, str) else None,
        })
        _append(store, session_id, PROPOSAL_REJECTED_EVENT, {
            "claim_id": safe_text(claim_id),
            "requested_by": safe_text(actor),
            "request_digest": request_digest,
            "rejection_type": type(exc).__name__,
            "rejection_reason": str(exc)[:1000],
            "governance": "PROPOSAL_REJECTED",
            "governance_decision": "DEFER",
            "verification_status": "FAILED",
            "severity": "HIGH",
            "previous_state": None,
            "proposed_state": "BLOCKED",
            "evidence_refs": [],
            "commit_sha": commit_sha if isinstance(commit_sha, str)
                and re.fullmatch(r"[0-9a-f]{40}", commit_sha) else None,
        }, _timestamp(None), history)
        raise


