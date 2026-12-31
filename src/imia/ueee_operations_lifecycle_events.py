"""Fail-closed operational lifecycle observations for canonical events E145-E160.

This adapter records observations in ResearchEventStore. It does not perform
storage repair, artifact deletion, schema migration, claim promotion, or other
host-governed side effects. Those actions require separate authorized systems.
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from imia.research_event_store import (
    ZERO_DIGEST,
    ResearchEventIdentityConflictError,
    ResearchEventIntegrityError,
    ResearchEventStore,
    canonical_json,
    event_digest,
)

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")

_RULES: dict[str, tuple[str, tuple[str, ...]]] = {
    "E145": ("DEDUPLICATE", ("idempotency_key", "input_sha256")),
    "E146": ("REJECT", ("idempotency_key", "input_sha256", "conflicting_input_sha256")),
    "E147": ("CONFLICT", ("record_id", "expected_version", "observed_version")),
    "E148": ("RECOVERY", ("transaction_id", "write_phase", "rollback_result")),
    "E149": ("RECOVERY", ("execution_id", "checkpoint_id", "recovery_result")),
    "E150": ("PENDING", ("storage_target", "retry_policy", "retry_attempt")),
    "E151": ("RESOURCE_LIMIT", ("storage_target", "quota_limit_bytes", "usage_bytes")),
    "E152": ("RECOVERY", ("evidence_record_id", "expected_sha256", "observed_sha256")),
    "E153": ("CANCELLED", ("cancellation_reason", "partial_evidence_artifact_id")),
    "E154": ("SUPERSEDED", ("superseded_by_experiment_id", "lineage_reference")),
    "E155": ("ARCHIVED", ("research_branch_id", "unresolved_gaps")),
    "E156": ("REVALIDATION", ("verifier_id", "prior_verifier_version", "new_verifier_version", "revalidation_scope")),
    "E157": ("MIGRATION", ("schema_id", "source_schema_version", "target_schema_version", "compatibility_result")),
    "E158": ("REASSESS", ("claim_reference", "invalid_evidence_record_id", "invalidity_reason")),
    "E159": ("GOVERNED", ("retention_policy_id", "retention_decision", "authorization_reference")),
    "E160": ("BLOCKED", ("incident_id", "recovery_diagnostic", "dependent_claims")),
}

_NUMERIC_FIELDS = {"expected_version", "observed_version", "quota_limit_bytes", "usage_bytes", "retry_attempt"}
_ALLOWED = {
    "E148": {"rollback_result": {"ROLLED_BACK", "RECOVERY_REQUIRED", "UNKNOWN"}},
    "E149": {"recovery_result": {"RECOVERED", "PARTIAL", "FAILED"}},
    "E150": {"retry_policy": {"SAFE_IDEMPOTENT", "NEW_ATTEMPT_REQUIRED", "NO_AUTOMATIC_RETRY"}},
    "E157": {"compatibility_result": {"PASS", "FAIL", "NOT_ASSESSED"}},
    "E159": {"retention_decision": {"ARCHIVE", "DELETE_REQUESTED", "RETAIN", "LEGAL_HOLD"}},
}


class OperationsLifecycleEvidenceError(ValueError):
    """Invalid or insufficient evidence for an E145-E160 event."""


def _required(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OperationsLifecycleEvidenceError(f"{field} is required")
    return value.strip()


def _timestamp(value: Any) -> str:
    result = _required(value, "observed_at")
    try:
        parsed = datetime.fromisoformat(result.replace("Z", "+00:00"))
    except ValueError as exc:
        raise OperationsLifecycleEvidenceError("observed_at must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise OperationsLifecycleEvidenceError("observed_at must include timezone offset")
    return result


def _append(
    store: ResearchEventStore, session_id: str, payload: dict[str, Any],
) -> dict[str, Any]:
    event_id = payload["event_id"]
    if event_id == "E145":
        identity_material = {
            "event_id": event_id,
            "experiment_id": payload.get("experiment_id"),
            "idempotency_key": payload["details"]["idempotency_key"],
        }
        fingerprint_material = {
            "event_id": event_id,
            "experiment_id": payload.get("experiment_id"),
            "idempotency_key": payload["details"]["idempotency_key"],
            "input_sha256": payload["details"]["input_sha256"],
        }
    else:
        identity_material = {
            "event_id": event_id,
            "observation_id": payload["observation_id"],
        }
        fingerprint_material = payload
    stable_payload = {
        **payload,
        "atomic_identity": hashlib.sha256(
            canonical_json(identity_material).encode("utf-8")
        ).hexdigest(),
        "record_fingerprint": hashlib.sha256(
            canonical_json(fingerprint_material).encode("utf-8")
        ).hexdigest(),
    }
    event = {
        "sequence": 0,
        "event_type": "UEEE_" + event_id,
        "payload": stable_payload,
        "previous_digest": ZERO_DIGEST,
    }
    event["event_digest"] = event_digest(event)
    try:
        stored, replayed = store.append_event_once(session_id, event)
    except ResearchEventIdentityConflictError as exc:
        message = (
            "experiment/idempotency key already exists with different input; record E146"
            if event_id == "E145"
            else "observation_id reused with conflicting evidence"
        )
        raise OperationsLifecycleEvidenceError(message) from exc
    return {**stored, "idempotent_replay": replayed}


def record_operations_lifecycle_event(
    *,
    event_id: str,
    observation: Mapping[str, Any],
    context: Mapping[str, Any] | None = None,
    event_store: ResearchEventStore | None = None,
    session_id: str | None = None,
) -> dict[str, Any]:
    """Validate and optionally append one bounded E145-E160 observation.

    E145 is idempotent for the same experiment/key/input digest. Reuse of an
    experiment identity with different input is represented by E146 and rejected.
    The function records decisions and evidence; it never executes destructive or
    privileged recovery, retention, migration, or claim-governance actions.
    """
    if event_id not in _RULES:
        raise OperationsLifecycleEvidenceError("event_id must be E145 through E160")
    if not isinstance(observation, Mapping):
        raise OperationsLifecycleEvidenceError("observation must be a mapping")
    context = context if isinstance(context, Mapping) else {}
    disposition, required_fields = _RULES[event_id]

    observed_at = _timestamp(observation.get("observed_at"))
    source_component = _required(observation.get("source_component"), "source_component")
    diagnostic = _required(observation.get("diagnostic"), "diagnostic")
    raw_artifact = _required(
        observation.get("raw_evidence_artifact_id"), "raw_evidence_artifact_id"
    )
    observation_id = _required(observation.get("observation_id"), "observation_id")
    scope = _required(observation.get("scope"), "scope")

    details: dict[str, Any] = {
        "diagnostic": diagnostic,
        "raw_evidence_artifact_id": raw_artifact,
    }
    for field in required_fields:
        value = observation.get(field)
        if field in _NUMERIC_FIELDS:
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise OperationsLifecycleEvidenceError(f"{field} must be a non-negative integer")
            details[field] = value
        elif field.endswith("_sha256"):
            digest = _required(value, field)
            if not _SHA256.fullmatch(digest):
                raise OperationsLifecycleEvidenceError(f"{field} must be lowercase SHA-256")
            details[field] = digest
        elif field == "unresolved_gaps" or field == "dependent_claims":
            if not isinstance(value, list) or any(
                not isinstance(item, str) or not item.strip() for item in value
            ):
                raise OperationsLifecycleEvidenceError(f"{field} must be a list of non-empty strings")
            details[field] = sorted({item.strip() for item in value})
        else:
            details[field] = _required(value, field)

    for field, allowed in _ALLOWED.get(event_id, {}).items():
        if details[field] not in allowed:
            raise OperationsLifecycleEvidenceError(
                f"{field} must be one of {', '.join(sorted(allowed))}"
            )

    if event_id == "E145" and (
        not _SHA256.fullmatch(details["input_sha256"])
    ):
        raise OperationsLifecycleEvidenceError("input_sha256 must be lowercase SHA-256")
    if event_id == "E146" and details["input_sha256"] == details["conflicting_input_sha256"]:
        raise OperationsLifecycleEvidenceError("E146 requires different input digests")
    if event_id == "E147" and details["expected_version"] == details["observed_version"]:
        raise OperationsLifecycleEvidenceError("E147 requires a version mismatch")
    if event_id == "E151" and details["usage_bytes"] <= details["quota_limit_bytes"]:
        raise OperationsLifecycleEvidenceError("E151 requires usage above the declared quota")
    if event_id == "E152":
        relation = "MATCH" if details["expected_sha256"] == details["observed_sha256"] else "MISMATCH"
        details["digest_relation"] = relation
        if relation == "MATCH":
            raise OperationsLifecycleEvidenceError("E152 requires a digest mismatch")
    if event_id == "E156" and details["prior_verifier_version"] == details["new_verifier_version"]:
        raise OperationsLifecycleEvidenceError("verifier revalidation requires distinct versions")
    if event_id == "E157" and details["source_schema_version"] == details["target_schema_version"]:
        raise OperationsLifecycleEvidenceError("schema migration requires distinct versions")
    if event_id == "E159":
        details["destructive_action_executed"] = False
        details["retention_execution"] = "AUTHORIZATION_AND_HOST_EXECUTION_REQUIRED"
    if event_id in {"E146", "E151", "E152", "E160"}:
        details["dependent_promotion"] = "BLOCKED"
    if event_id in {"E156", "E157", "E158"}:
        details["historical_claim_acceptance"] = "REASSESSMENT_REQUIRED"
    if event_id == "E160":
        details["recovery_status"] = "FAILED"
        details["dependent_claims_blocked"] = True

    experiment_id = context.get("experiment_id")
    source_commit = context.get("source_commit")
    if experiment_id is not None:
        experiment_id = _required(experiment_id, "experiment_id")
    if source_commit is not None and (
        not isinstance(source_commit, str) or not _COMMIT.fullmatch(source_commit)
    ):
        raise OperationsLifecycleEvidenceError("source_commit must be a full lowercase Git SHA")
    orphan = not all((
        isinstance(experiment_id, str) and bool(experiment_id),
        isinstance(source_commit, str) and bool(source_commit),
        isinstance(context.get("source_component"), str) and bool(context.get("source_component").strip()),
    ))
    payload = {
        "event_id": event_id,
        "disposition": "BLOCKED" if orphan else disposition,
        "proposed_transition": disposition,
        "experiment_id": experiment_id,
        "source_component": source_component,
        "source_commit": source_commit,
        "observed_at": observed_at,
        "observation_id": observation_id,
        "scope": scope,
        "orphan_event": orphan,
        "details": details,
        "dependent_promotion": "BLOCKED" if orphan or event_id in {"E146", "E151", "E152", "E160"} else "NOT_AUTHORIZED",
        "raw_evidence_preserved_by_reference": True,
        "original_event_overwrite": "PROHIBITED",
        "claim_state_transition": "NONE",
        "tect_x_governance": "REVIEW_REQUIRED",
        "scientific_truth_established": False,
    }

    if event_store is not None and event_id in {"E145", "E146"} and not orphan:
        if not isinstance(event_store, ResearchEventStore):
            raise OperationsLifecycleEvidenceError("event_store must be a ResearchEventStore")
        history = event_store.read_events(_required(session_id, "session_id"))
        prior = [
            item.get("payload", {}) for item in history
            if item.get("event_type") == "UEEE_E145"
            and item.get("payload", {}).get("experiment_id") == experiment_id
            and item.get("payload", {}).get("details", {}).get("idempotency_key") == details["idempotency_key"]
        ]
        if event_id == "E145" and prior:
            if prior[-1].get("details", {}).get("input_sha256") == details["input_sha256"]:
                return {
                    "event": prior[-1], "persisted": True, "idempotent_replay": True,
                    "duplicate_of": prior[-1].get("observation_id"),
                }
            raise OperationsLifecycleEvidenceError(
                "experiment/idempotency key already exists with different input; record E146"
            )
        if event_id == "E146" and (
            not prior
            or prior[-1].get("details", {}).get("input_sha256") != details["input_sha256"]
        ):
            raise OperationsLifecycleEvidenceError(
                "E146 must reference the previously recorded E145 input digest"
            )

    if event_store is None:
        return {"event": payload, "persisted": False}
    if not isinstance(event_store, ResearchEventStore) or not isinstance(session_id, str) or not session_id.strip():
        raise OperationsLifecycleEvidenceError("valid event_store and session_id are required for persistence")
    record = _append(event_store, session_id, payload)
    return {
        "event": payload, "record": record, "persisted": True,
        "idempotent_replay": record["idempotent_replay"],
    }
