"""Fail-closed CI/repository-governance event classifier (E097-E110).

Observations are bound to exact commits and retained in the existing append-only
ResearchEventStore. This records CI evidence; it does not authorize merges,
change claims, or establish scientific validity.
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from typing import Any

from imia.research_event_store import (
    ZERO_DIGEST,
    ResearchEventIntegrityError,
    ResearchEventStore,
    canonical_json,
    event_digest,
)

_COMMIT = re.compile(r"^[0-9a-f]{40}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_EVENT_DISPOSITION = {
    "E097": "PASS", "E098": "REPAIR", "E099": "PENDING",
    "E100": "CANCELLED", "E101": "TIMEOUT", "E102": "REVIEW",
    "E103": "BLOCKED", "E104": "STALE", "E105": "REVERIFY",
    "E106": "BLOCKED", "E107": "BLOCKED", "E108": "BLOCKED",
    "E109": "PENDING", "E110": "REVIEW",
}
_ALLOWED = set(_EVENT_DISPOSITION)


class CIGovernanceEvidenceError(ValueError):
    """Raised when a CI governance observation is incomplete or contradictory."""


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CIGovernanceEvidenceError(f"{field} must be a non-empty string")
    return value.strip()


def _commit(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _COMMIT.fullmatch(value):
        raise CIGovernanceEvidenceError(f"{field} must be a lowercase full Git commit SHA")
    return value


def _strings(value: Any, field: str) -> list[str]:
    if not isinstance(value, (list, tuple)) or not value:
        raise CIGovernanceEvidenceError(f"{field} must be a non-empty sequence")
    result = [_text(item, field) for item in value]
    if len(result) != len(set(result)):
        raise CIGovernanceEvidenceError(f"{field} must contain unique values")
    return sorted(result)


def _append(store: ResearchEventStore, session_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    history = store.read_events(session_id)
    fingerprint = hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
    payload = {**payload, "record_fingerprint": fingerprint}
    prior = [
        item for item in history
        if item.get("event_type") == f"UEEE_{payload['event_id']}"
        and item.get("payload", {}).get("observation_id") == payload["observation_id"]
    ]
    if len(prior) > 1:
        raise ResearchEventIntegrityError("multiple CI observations share an observation_id")
    if prior:
        if prior[0]["payload"].get("record_fingerprint") != fingerprint:
            raise CIGovernanceEvidenceError("observation_id already has conflicting evidence")
        return {**prior[0], "idempotent_replay": True}
    event = {
        "sequence": len(history),
        "event_type": f"UEEE_{payload['event_id']}",
        "payload": payload,
        "previous_digest": history[-1]["event_digest"] if history else ZERO_DIGEST,
    }
    event["event_digest"] = event_digest(event)
    try:
        store.append_event(session_id, event)
    except ResearchEventIntegrityError:
        concurrent = store.read_events(session_id)
        matches = [
            item for item in concurrent
            if item.get("event_type") == f"UEEE_{payload['event_id']}"
            and item.get("payload", {}).get("observation_id") == payload["observation_id"]
        ]
        if len(matches) != 1 or matches[0]["payload"].get("record_fingerprint") != fingerprint:
            raise
        return {**matches[0], "idempotent_replay": True}
    return {**event, "idempotent_replay": False}


def record_ci_governance_event(
    *,
    event_id: str,
    context: Mapping[str, Any],
    observation: Mapping[str, Any],
    event_store: ResearchEventStore | None = None,
    session_id: str | None = None,
) -> dict[str, Any]:
    """Validate and record one E097-E110 CI/repository governance observation.

    Common observation fields: observation_id, workflow, run_id, observed_commit.
    Event-specific fields are validated below. For E097, conclusion must be
    success and observed_commit must exactly equal context.source_commit.
    """
    if event_id not in _ALLOWED:
        raise CIGovernanceEvidenceError("event_id must be E097 through E110")
    if not isinstance(context, Mapping) or not isinstance(observation, Mapping):
        raise CIGovernanceEvidenceError("context and observation must be mappings")

    experiment_id = _text(context.get("experiment_id"), "experiment_id")
    source_component = _text(context.get("source_component"), "source_component")
    source_commit = _commit(context.get("source_commit"), "context.source_commit")
    observation_id = _text(observation.get("observation_id"), "observation_id")
    workflow = _text(observation.get("workflow"), "workflow")
    run_id = _text(observation.get("run_id"), "run_id")
    observed_commit = _commit(observation.get("observed_commit"), "observed_commit")

    details: dict[str, Any] = {
        "workflow": workflow,
        "run_id": run_id,
        "observed_commit": observed_commit,
    }
    disposition = _EVENT_DISPOSITION[event_id]

    if event_id == "E097":
        if observed_commit != source_commit:
            raise CIGovernanceEvidenceError("E097 passing evidence must bind to exact context commit")
        if observation.get("conclusion") != "success":
            raise CIGovernanceEvidenceError("E097 requires conclusion='success'")
        details.update({
            "conclusion": "success",
            "check_name": _text(observation.get("check_name"), "check_name"),
            "exact_head_evidence": True,
        })
    elif event_id == "E098":
        if observation.get("conclusion") != "failure":
            raise CIGovernanceEvidenceError("E098 requires conclusion='failure'")
        details.update({
            "conclusion": "failure",
            "check_name": _text(observation.get("check_name"), "check_name"),
            "log_artifact_id": _text(observation.get("log_artifact_id"), "log_artifact_id"),
            "diagnostic": _text(observation.get("diagnostic"), "diagnostic"),
        })
    elif event_id == "E099":
        if observation.get("status") != "queued":
            raise CIGovernanceEvidenceError("E099 requires status='queued'")
        details["status"] = "queued"
    elif event_id == "E100":
        if observation.get("status") != "cancelled":
            raise CIGovernanceEvidenceError("E100 requires status='cancelled'")
        details.update({"status": "cancelled", "cancellation_reason": _text(
            observation.get("cancellation_reason"), "cancellation_reason")})
    elif event_id == "E101":
        if observation.get("status") != "timed_out":
            raise CIGovernanceEvidenceError("E101 requires status='timed_out'")
        details.update({"status": "timed_out", "timeout_seconds": observation.get("timeout_seconds")})
        value = details["timeout_seconds"]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise CIGovernanceEvidenceError("timeout_seconds must be positive")
    elif event_id == "E102":
        if observation.get("status") != "skipped":
            raise CIGovernanceEvidenceError("E102 requires status='skipped'")
        details.update({"status": "skipped", "skip_reason": _text(
            observation.get("skip_reason"), "skip_reason"),
            "skip_permitted": observation.get("skip_permitted")})
        if not isinstance(details["skip_permitted"], bool):
            raise CIGovernanceEvidenceError("skip_permitted must be explicitly boolean")
    elif event_id == "E103":
        required = _strings(observation.get("required_checks"), "required_checks")
        raw_observed = observation.get("observed_checks")
        if not isinstance(raw_observed, (list, tuple)):
            raise CIGovernanceEvidenceError("observed_checks must be a sequence")
        observed = (
            _strings(raw_observed, "observed_checks") if raw_observed else []
        )
        missing = sorted(set(required) - set(observed))
        if not missing:
            raise CIGovernanceEvidenceError("E103 requires at least one missing required check")
        details.update({"required_checks": required, "observed_checks": observed,
                        "missing_required_checks": missing})
    elif event_id == "E104":
        if observed_commit == source_commit:
            raise CIGovernanceEvidenceError("E104 requires a stale commit different from context")
        details.update({"expected_commit": source_commit, "stale_final_head_evidence": True})
    elif event_id == "E105":
        prior = _commit(observation.get("successful_ci_commit"), "successful_ci_commit")
        current = _commit(observation.get("current_commit"), "current_commit")
        if prior == current:
            raise CIGovernanceEvidenceError("E105 requires a commit change after successful CI")
        details.update({"successful_ci_commit": prior, "current_commit": current,
                        "new_ci_required": True})
    elif event_id == "E106":
        details.update({
            "conflicting_commits": _strings(observation.get("conflicting_commits"), "conflicting_commits"),
            "conflict_description": _text(observation.get("conflict_description"), "conflict_description"),
            "reconciliation_required": True,
        })
    elif event_id == "E107":
        details.update({
            "rejection_reason": _text(observation.get("rejection_reason"), "rejection_reason"),
            "protection_requirement": _text(observation.get("protection_requirement"), "protection_requirement"),
        })
    elif event_id == "E108":
        if observation.get("required_gates_passed") is not False:
            raise CIGovernanceEvidenceError("E108 requires required_gates_passed=False")
        details.update({"required_gates_passed": False,
                        "merge_prevented": observation.get("merge_prevented")})
        if not isinstance(details["merge_prevented"], bool):
            raise CIGovernanceEvidenceError("merge_prevented must be explicitly boolean")
    elif event_id == "E109":
        details.update({
            "outage_diagnostic": _text(observation.get("outage_diagnostic"), "outage_diagnostic"),
            "rerun_status": observation.get("rerun_status", "NOT_YET_RUN"),
        })
        if details["rerun_status"] not in {"NOT_YET_RUN", "QUEUED", "COMPLETED"}:
            raise CIGovernanceEvidenceError("rerun_status is invalid")
    elif event_id == "E110":
        old_digest = observation.get("previous_workflow_config_digest")
        new_digest = observation.get("current_workflow_config_digest")
        if not isinstance(old_digest, str) or not _SHA256.fullmatch(old_digest):
            raise CIGovernanceEvidenceError("previous_workflow_config_digest must be SHA-256")
        if not isinstance(new_digest, str) or not _SHA256.fullmatch(new_digest):
            raise CIGovernanceEvidenceError("current_workflow_config_digest must be SHA-256")
        if old_digest == new_digest:
            raise CIGovernanceEvidenceError("E110 requires changed workflow configuration")
        details.update({
            "previous_workflow_config_digest": old_digest,
            "current_workflow_config_digest": new_digest,
            "trust_boundary_review_required": True,
        })

    payload = {
        "event_id": event_id,
        "disposition": disposition,
        "experiment_id": experiment_id,
        "source_component": source_component,
        "source_commit": source_commit,
        "observation_id": observation_id,
        "details": details,
        "claim_state_transition": "NONE",
        "evidence_promotion": "NOT_AUTHORIZED",
        "merge_authorization": "NOT_GRANTED",
        "tect_x_governance": "REVIEW_REQUIRED",
    }
    result = {"event": payload, "persisted": False, "idempotent_replay": False}
    if event_store is not None:
        if not isinstance(event_store, ResearchEventStore):
            raise TypeError("event_store must be a ResearchEventStore")
        if not isinstance(session_id, str) or not session_id.strip():
            raise CIGovernanceEvidenceError("session_id is required with event_store")
        record = _append(event_store, session_id, payload)
        result.update({"record": record, "persisted": True,
                       "idempotent_replay": record["idempotent_replay"]})
    return result
