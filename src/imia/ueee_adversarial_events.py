"""Fail-closed adversarial/security eventuality records E111-E125."""
from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from imia.research_event_store import (
    ZERO_DIGEST, ResearchEventIntegrityError, ResearchEventStore,
    canonical_json, event_digest,
)

_SHA = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")
_POLICIES = {
    "E111": ("REJECT", "REJECT", "malformed_cnf"),
    "E112": ("RESOURCE_LIMIT", "RESOURCE_LIMIT", "cnf_size"),
    "E113": ("REJECT", "REJECT", "integer_overflow"),
    "E114": ("RESOURCE_LIMIT", "RESOURCE_LIMIT", "memory_exhaustion"),
    "E115": ("REJECT", "REJECT", "parser_dos"),
    "E116": ("REJECT", "REJECT", "path_traversal"),
    "E117": ("REJECT", "REJECT", "artifact_substitution"),
    "E118": ("REVIEW", "REVIEW", "file_race"),
    "E119": ("QUARANTINE", "QUARANTINE", "dependency_compromise"),
    "E120": ("BLOCKED", "BLOCKED", "permission_escalation"),
    "E121": ("SECURITY_INCIDENT", "SECURITY_INCIDENT", "secret_exposure"),
    "E122": ("BLOCKED", "BLOCKED", "untrusted_verifier_change"),
    "E123": ("REPAIR", "REPAIR", "fuzz_crash"),
    "E124": ("RED_TEAM", "RED_TEAM", "semantic_disagreement"),
    "E125": ("REVIEW", "REVIEW", "unexpected_adversarial_pass"),
}


class AdversarialEvidenceError(ValueError):
    """Invalid or unsafe adversarial-event evidence."""


def _required(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AdversarialEvidenceError(f"{field} is required")
    return value.strip()


def _append(store: ResearchEventStore, session_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    history = store.read_events(session_id)
    fingerprint = hashlib.sha256(canonical_json(payload).encode()).hexdigest()
    payload = {**payload, "record_fingerprint": fingerprint}
    matches = [e for e in history if e.get("event_type") == "UEEE_" + payload["event_id"]
               and e.get("payload", {}).get("observation_id") == payload["observation_id"]]
    if len(matches) > 1:
        raise ResearchEventIntegrityError("duplicate observation identifiers in event history")
    if matches:
        if matches[0]["payload"].get("record_fingerprint") != fingerprint:
            raise AdversarialEvidenceError("observation_id reused with conflicting evidence")
        return {**matches[0], "idempotent_replay": True}
    event = {"sequence": len(history), "event_type": "UEEE_" + payload["event_id"],
             "payload": payload,
             "previous_digest": history[-1]["event_digest"] if history else ZERO_DIGEST}
    event["event_digest"] = event_digest(event)
    store.append_event(session_id, event)
    return {**event, "idempotent_replay": False}


def record_adversarial_event(
    *, event_id: str, observation: Mapping[str, Any],
    context: Mapping[str, Any] | None = None,
    event_store: ResearchEventStore | None = None,
    session_id: str | None = None,
) -> dict[str, Any]:
    """Classify E111-E125 without executing attacker-controlled input.

    Raw evidence is referenced by immutable artifact identity; secrets and raw
    payload bytes must not be copied into the event. Unknown context creates an
    orphan record and remains blocked from dependent promotion.
    """
    if event_id not in _POLICIES:
        raise AdversarialEvidenceError("event_id must be E111 through E125")
    if not isinstance(observation, Mapping):
        raise AdversarialEvidenceError("observation must be a mapping")
    context = context if isinstance(context, Mapping) else {}
    disposition, transition, kind = _POLICIES[event_id]
    observed_at = _required(observation.get("observed_at"), "observed_at")
    try:
        parsed = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise AdversarialEvidenceError("observed_at must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise AdversarialEvidenceError("observed_at must include timezone offset")
    source = _required(observation.get("source_component"), "source_component")
    diagnostic = _required(observation.get("diagnostic"), "diagnostic")
    raw_artifact = _required(observation.get("raw_evidence_artifact_id"), "raw_evidence_artifact_id")
    observation_id = _required(observation.get("observation_id"), "observation_id")
    source_commit = context.get("source_commit")
    if source_commit is not None and (not isinstance(source_commit, str) or not _COMMIT.fullmatch(source_commit)):
        raise AdversarialEvidenceError("source_commit must be a full lowercase Git SHA")
    artifact_digest = observation.get("input_sha256")
    if artifact_digest is not None and (not isinstance(artifact_digest, str) or not _SHA.fullmatch(artifact_digest)):
        raise AdversarialEvidenceError("input_sha256 must be a lowercase SHA-256 digest")

    details: dict[str, Any] = {
        "event_kind": kind, "diagnostic": diagnostic,
        "raw_evidence_artifact_id": raw_artifact,
        "input_sha256": artifact_digest,
    }
    if event_id == "E112":
        limit, observed = observation.get("configured_limit"), observation.get("observed_size")
        if any(isinstance(x, bool) or not isinstance(x, int) or x < 0 for x in (limit, observed)) or observed <= limit:
            raise AdversarialEvidenceError("E112 requires non-negative integer observed_size > configured_limit")
        details.update({"configured_limit": limit, "observed_size": observed})
    elif event_id == "E113":
        operation = _required(observation.get("operation"), "operation")
        details["operation"] = operation
        for field in ("left_operand", "right_operand", "bit_width"):
            value = observation.get(field)
            if isinstance(value, bool) or not isinstance(value, int):
                raise AdversarialEvidenceError(f"{field} must be an integer")
            details[field] = value
        if details["bit_width"] <= 0:
            raise AdversarialEvidenceError("bit_width must be positive")
    elif event_id == "E114":
        limit, peak = observation.get("memory_limit_bytes"), observation.get("peak_memory_bytes")
        if any(isinstance(x, bool) or not isinstance(x, int) or x < 0 for x in (limit, peak)):
            raise AdversarialEvidenceError("memory limits and peak must be non-negative integers")
        details.update({"memory_limit_bytes": limit, "peak_memory_bytes": peak})
    elif event_id == "E116":
        path = _required(observation.get("untrusted_path"), "untrusted_path")
        details["path_rejected"] = True
        details["path_fingerprint"] = hashlib.sha256(path.encode()).hexdigest()
    elif event_id == "E117":
        expected, actual = observation.get("expected_sha256"), observation.get("actual_sha256")
        if any(not isinstance(x, str) or not _SHA.fullmatch(x) for x in (expected, actual)) or expected == actual:
            raise AdversarialEvidenceError("E117 requires distinct valid expected and actual SHA-256 digests")
        details.update({"expected_sha256": expected, "actual_sha256": actual, "substitution_detected": True})
    elif event_id == "E119":
        details["dependency_identity"] = _required(observation.get("dependency_identity"), "dependency_identity")
        details["pinned_version"] = _required(observation.get("pinned_version"), "pinned_version")
    elif event_id == "E120":
        details["requested_permission"] = _required(observation.get("requested_permission"), "requested_permission")
        details["granted_permission"] = _required(observation.get("granted_permission"), "granted_permission")
    elif event_id == "E121":
        details["secret_type"] = _required(observation.get("secret_type"), "secret_type")
        details["credential_material_captured"] = False
        details["containment_required"] = True
    elif event_id == "E122":
        details["verifier_path"] = _required(observation.get("verifier_path"), "verifier_path")
        details["review_reference"] = observation.get("review_reference")
        details["independent_review_required"] = True
    elif event_id in {"E123", "E124", "E125"}:
        details["test_case_artifact_id"] = _required(observation.get("test_case_artifact_id"), "test_case_artifact_id")
        if event_id == "E124":
            details["minimized_counterexample_artifact_id"] = _required(
                observation.get("minimized_counterexample_artifact_id"), "minimized_counterexample_artifact_id")
        if event_id == "E125":
            details["test_expectation"] = _required(observation.get("test_expectation"), "test_expectation")
            details["observed_result"] = _required(observation.get("observed_result"), "observed_result")
    if event_id == "E118":
        details["safe_snapshot_required"] = True
        details["race_detection_evidence"] = _required(observation.get("race_detection_evidence"), "race_detection_evidence")
    if event_id == "E115":
        details["parser_resource_limit"] = _required(observation.get("parser_resource_limit"), "parser_resource_limit")
    if event_id == "E111":
        details["rejection_reason"] = _required(observation.get("rejection_reason"), "rejection_reason")

    orphan = not all(isinstance(context.get(k), str) and context.get(k).strip()
                     for k in ("experiment_id", "source_component", "source_commit"))
    payload = {
        "event_id": event_id, "disposition": "BLOCKED" if orphan else disposition,
        "proposed_transition": transition,
        "experiment_id": context.get("experiment_id"),
        "source_component": source, "source_commit": source_commit,
        "observed_at": observed_at, "observation_id": observation_id,
        "orphan_event": orphan, "details": details,
        "dependent_promotion": "BLOCKED" if orphan else "NOT_AUTHORIZED",
        "raw_evidence_preserved_by_reference": True,
        "original_event_overwrite": "PROHIBITED",
        "claim_state_transition": "NONE",
        "tect_x_governance": "REVIEW_REQUIRED",
    }
    if event_store is None:
        return {"event": payload, "persisted": False}
    if not isinstance(event_store, ResearchEventStore) or not isinstance(session_id, str) or not session_id.strip():
        raise AdversarialEvidenceError("valid event_store and session_id are required for persistence")
    record = _append(event_store, session_id, payload)
    return {"event": payload, "record": record, "persisted": True,
            "idempotent_replay": record["idempotent_replay"]}
