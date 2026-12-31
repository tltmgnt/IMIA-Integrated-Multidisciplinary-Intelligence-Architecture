"""Fail-closed research-claim eventuality records E126-E144.

These records classify bounded evidence and governance conditions. They do not
prove mathematical claims, authenticate sources, or authorize claim promotion.
"""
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

# status, proposed transition, event kind, required event-specific fields
_RULES: dict[str, tuple[str, str, str, tuple[str, ...]]] = {
    "E126": ("SUPPORTED_BOUNDED", "SUPPORTED", "finite_sat_instance_verified",
             ("instance_sha256", "sat_witness_artifact_id", "solver_identity", "witness_verifier_identity", "witness_verification_result")),
    "E127": ("SUPPORTED_BOUNDED", "SUPPORTED", "finite_unsat_instance_verified",
             ("instance_sha256", "proof_certificate_artifact_id", "certificate_format", "verifier_identity", "certificate_verification_result")),
    "E128": ("UNVERIFIED", "UNVERIFIED", "solver_status_without_certificate",
             ("instance_sha256", "solver_status", "solver_identity")),
    "E129": ("SUPPORTED_BOUNDED", "SUPPORTED", "benchmark_performance_improved",
             ("benchmark_id", "metric_name", "baseline_value", "observed_value", "metric_direction", "dataset_artifact_id")),
    "E130": ("SUPPORTED_BOUNDED", "SUPPORTED", "benchmark_performance_worsened",
             ("benchmark_id", "metric_name", "baseline_value", "observed_value", "metric_direction", "dataset_artifact_id")),
    "E131": ("UNPROVEN", "UNPROVEN", "asymptotic_improvement_without_proof",
             ("claim_reference", "claimed_bound", "proof_gap")),
    "E132": ("UNPROVEN", "UNPROVEN", "lower_bound_without_proof",
             ("claim_reference", "claimed_bound", "proof_gap")),
    "E133": ("REJECTED", "REJECTED", "conjecture_counterexample",
             ("claim_reference", "counterexample_artifact_id")),
    "E134": ("DISPUTED", "DISPUTED", "independent_result_contradiction",
             ("claim_reference", "independent_result_artifact_id", "contradiction_summary")),
    "E135": ("REVIEW", "REVIEW", "unstated_proof_assumption",
             ("claim_reference", "assumption_description", "affected_inference")),
    "E136": ("REJECT", "REJECT", "proof_logical_gap",
             ("claim_reference", "inference_reference", "gap_description")),
    "E137": ("REASSESS", "REASSESS", "new_evidence_changes_claim",
             ("claim_reference", "prior_evidence_artifact_id", "new_evidence_artifact_id")),
    "E138": ("REPRODUCED_BOUNDED", "REPRODUCED", "independent_reproduction",
             ("claim_reference", "reproduction_artifact_id", "independent_reviewer", "reproduction_scope")),
    "E139": ("DISPUTED", "DISPUTED", "claim_not_reproduced",
             ("claim_reference", "reproduction_attempt_artifact_id", "failure_diagnostic")),
    "E140": ("INCONCLUSIVE", "INCONCLUSIVE", "insufficient_evidence",
             ("claim_reference", "missing_evidence")),
    "E141": ("UNDER_REVIEW", "UNDER_REVIEW", "p_equals_np_claim_proposed",
             ("claim_reference", "proof_package_artifact_id", "formal_system_or_proof_format")),
    "E142": ("UNDER_REVIEW", "UNDER_REVIEW", "p_differs_from_np_claim_proposed",
             ("claim_reference", "proof_package_artifact_id", "formal_system_or_proof_format")),
    "E143": ("SUPPORTED_BOUNDED", "SUPPORTED_BOUNDED", "restricted_theorem_scope",
             ("claim_reference", "theorem_artifact_id", "proved_scope", "excluded_scope")),
    "E144": ("REJECT", "REJECT", "conclusion_exceeds_evidence_scope",
             ("claim_reference", "claimed_scope", "evidence_scope", "scope_gap")),
}


class ResearchClaimEvidenceError(ValueError):
    """Invalid or insufficient evidence for a research-claim event."""


def _required(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ResearchClaimEvidenceError(f"{field} is required")
    return value.strip()


def _append(store: ResearchEventStore, session_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    history = store.read_events(session_id)
    fingerprint = hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
    stable_payload = {**payload, "record_fingerprint": fingerprint}
    matches = [
        event for event in history
        if event.get("event_type") == "UEEE_" + payload["event_id"]
        and event.get("payload", {}).get("observation_id") == payload["observation_id"]
    ]
    if len(matches) > 1:
        raise ResearchEventIntegrityError("duplicate observation identifiers in event history")
    if matches:
        if matches[0]["payload"].get("record_fingerprint") != fingerprint:
            raise ResearchClaimEvidenceError("observation_id reused with conflicting evidence")
        return {**matches[0], "idempotent_replay": True}
    event = {
        "sequence": len(history),
        "event_type": "UEEE_" + payload["event_id"],
        "payload": stable_payload,
        "previous_digest": history[-1]["event_digest"] if history else ZERO_DIGEST,
    }
    event["event_digest"] = event_digest(event)
    store.append_event(session_id, event)
    return {**event, "idempotent_replay": False}


def record_research_claim_event(
    *, event_id: str, observation: Mapping[str, Any],
    context: Mapping[str, Any] | None = None,
    event_store: ResearchEventStore | None = None,
    session_id: str | None = None,
) -> dict[str, Any]:
    """Append a bounded research-claim observation; never promote a claim.

    Finite SAT/UNSAT outcomes remain instance-scoped. Solver status without a
    certificate is UNVERIFIED. P-vs-NP proposals remain UNDER_REVIEW regardless
    of the presence of a submitted proof package.
    """
    if event_id not in _RULES:
        raise ResearchClaimEvidenceError("event_id must be E126 through E144")
    if not isinstance(observation, Mapping):
        raise ResearchClaimEvidenceError("observation must be a mapping")
    context = context if isinstance(context, Mapping) else {}
    status, transition, kind, required_fields = _RULES[event_id]

    observed_at = _required(observation.get("observed_at"), "observed_at")
    try:
        parsed = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ResearchClaimEvidenceError("observed_at must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ResearchClaimEvidenceError("observed_at must include timezone offset")

    source_component = _required(observation.get("source_component"), "source_component")
    diagnostic = _required(observation.get("diagnostic"), "diagnostic")
    raw_artifact = _required(observation.get("raw_evidence_artifact_id"), "raw_evidence_artifact_id")
    observation_id = _required(observation.get("observation_id"), "observation_id")
    scope = _required(observation.get("scope"), "scope")
    source_commit = context.get("source_commit")
    if source_commit is not None and (
        not isinstance(source_commit, str) or not _COMMIT.fullmatch(source_commit)
    ):
        raise ResearchClaimEvidenceError("source_commit must be a full lowercase Git SHA")
    for digest_field in ("input_sha256", "instance_sha256"):
        digest = observation.get(digest_field)
        if digest is not None and (not isinstance(digest, str) or not _SHA.fullmatch(digest)):
            raise ResearchClaimEvidenceError(f"{digest_field} must be a lowercase SHA-256 digest")

    details: dict[str, Any] = {
        "event_kind": kind,
        "diagnostic": diagnostic,
        "raw_evidence_artifact_id": raw_artifact,
        "input_sha256": observation.get("input_sha256"),
    }
    for field in required_fields:
        value = observation.get(field)
        if field in {"baseline_value", "observed_value"}:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ResearchClaimEvidenceError(f"{field} must be a finite numeric value")
            if value != value or value in (float("inf"), float("-inf")):
                raise ResearchClaimEvidenceError(f"{field} must be finite")
            details[field] = value
        else:
            details[field] = _required(value, field)

    if event_id in {"E126", "E127"}:
        details["conclusion_scope"] = "FINITE_INSTANCE_ONLY"
        details["generalization_authorized"] = False
    if event_id == "E126" and details["witness_verification_result"].upper() != "PASS":
        raise ResearchClaimEvidenceError("E126 witness verification result must be PASS")
    if event_id == "E127":
        details["certificate_required"] = True
        if details["certificate_verification_result"].upper() != "PASS":
            raise ResearchClaimEvidenceError("E127 certificate verification result must be PASS")
    if event_id == "E128":
        if observation.get("proof_certificate_artifact_id"):
            raise ResearchClaimEvidenceError("E128 is only for solver status without a certificate")
        details["certificate_present"] = False
        details["verification_status"] = "UNVERIFIED"
    if event_id in {"E129", "E130"}:
        direction = details["metric_direction"].lower()
        if direction not in {"lower_is_better", "higher_is_better"}:
            raise ResearchClaimEvidenceError("metric_direction must be lower_is_better or higher_is_better")
        improved = (details["observed_value"] < details["baseline_value"] if direction == "lower_is_better"
                    else details["observed_value"] > details["baseline_value"])
        if improved != (event_id == "E129") or details["observed_value"] == details["baseline_value"]:
            raise ResearchClaimEvidenceError("benchmark values do not match the E129/E130 direction")
        details["result_scope"] = "DECLARED_BENCHMARK_AND_DATASET_ONLY"
        details["causal_or_asymptotic_claim_authorized"] = False
    if event_id in {"E131", "E132", "E135", "E136", "E140", "E144"}:
        details["claim_promotion"] = "BLOCKED"
    if event_id == "E133":
        details["counterexample_scope"] = "CLAIM_REFERENCE_ONLY"
    if event_id == "E138":
        details["reproduction_scope"] = details["reproduction_scope"]
        details["independent_review_recorded"] = True
        details["reproduction_is_not_universal_proof"] = True
    if event_id in {"E141", "E142"}:
        details["review_gate"] = "INDEPENDENT_FORMAL_AND_HUMAN_REVIEW_REQUIRED"
        details["claim_acceptance"] = "NOT_AUTHORIZED"
    if event_id == "E143":
        details["claim_scope"] = "RESTRICTED_TO_PROVED_SCOPE"
        details["generalization_authorized"] = False
    if event_id == "E144":
        details["promotion_blocked"] = True

    orphan = not all(
        isinstance(context.get(field), str) and context.get(field).strip()
        for field in ("experiment_id", "source_component", "source_commit")
    )
    payload = {
        "event_id": event_id,
        "disposition": "BLOCKED" if orphan else status,
        "proposed_transition": transition,
        "experiment_id": context.get("experiment_id"),
        "source_component": source_component,
        "source_commit": source_commit,
        "observed_at": observed_at,
        "observation_id": observation_id,
        "scope": scope,
        "orphan_event": orphan,
        "details": details,
        "dependent_promotion": "BLOCKED" if orphan or event_id in {"E131", "E132", "E135", "E136", "E140", "E144"} else "NOT_AUTHORIZED",
        "raw_evidence_preserved_by_reference": True,
        "original_event_overwrite": "PROHIBITED",
        "claim_state_transition": "NONE",
        "tect_x_governance": "REVIEW_REQUIRED",
        "scientific_truth_established": False,
    }
    if event_store is None:
        return {"event": payload, "persisted": False}
    if not isinstance(event_store, ResearchEventStore) or not isinstance(session_id, str) or not session_id.strip():
        raise ResearchClaimEvidenceError("valid event_store and session_id are required for persistence")
    record = _append(event_store, session_id, payload)
    return {
        "event": payload, "record": record, "persisted": True,
        "idempotent_replay": record["idempotent_replay"],
    }
