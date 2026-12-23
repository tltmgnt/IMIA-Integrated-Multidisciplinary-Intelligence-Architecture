"""Milestone 36: evidence consensus and reviewer-authorized TECT-X transitions.

Assessment is deterministic and non-mutating. Authorization creates a new
ProofRegistry value only after an explicit, digest-bound human attestation.
"""
from __future__ import annotations
from dataclasses import replace
from datetime import datetime
from hashlib import sha256
import json
from typing import Any, Mapping

from imia.proof_registry import ProofRegistry

TECT_STATES = frozenset({"PROPOSED", "UNDER_REVIEW", "SUPPORTED", "REPRODUCED",
                         "REJECTED", "INCONCLUSIVE", "FURTHER_TESTING"})
POSITIVE_DECISIONS = frozenset({"SUPPORTED", "REPRODUCED"})
NEGATIVE_DECISIONS = frozenset({"REJECTED", "INCONCLUSIVE", "FURTHER_TESTING"})

def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")

def _digest(value: Any) -> str:
    return sha256(_canonical(value)).hexdigest()

def _aware(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a timezone-aware ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be a timezone-aware ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.isoformat()

def assess_claim_evidence(
    registry: ProofRegistry, *, claim_id: str, formal_check_id: str,
    traceability_review_id: str, axiom_audit_id: str,
    reproduction_ids: tuple[str, ...], kernel_consensus_id: str,
    freshness: Mapping[str, Any],
) -> dict[str, Any]:
    """Build an auditable, fail-closed evidence assessment; never changes registry."""
    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    # A selected axiom-audit/source mismatch is an assessment blocker, not a
    # reason to hide the failed gate behind an exception. Other registry
    # integrity failures remain fatal.
    selected_mismatch = f"axiom audit source/formal-check hash mismatch: {axiom_audit_id}"
    errors = [error for error in errors if error != selected_mismatch]
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))
    claims = {x.id: x for x in registry.claims}
    if claim_id not in claims:
        raise ValueError("unknown claim_id")
    if not isinstance(reproduction_ids, tuple) or not reproduction_ids:
        raise ValueError("at least one reproduction evidence ID is required")
    if not isinstance(freshness, Mapping):
        raise TypeError("freshness must be a mapping")
    formal = next((x for x in registry.formal_checks if x.id == formal_check_id), None)
    trace = next((x for x in registry.traceability_reviews if x.id == traceability_review_id), None)
    audit = next((x for x in registry.axiom_audits if x.id == axiom_audit_id), None)
    reproductions = [next((x for x in registry.independent_reproductions if x.id == rid), None)
                     for rid in reproduction_ids]
    consensus = next((x for x in registry.kernel_consensus if x.id == kernel_consensus_id), None)
    gates = {
        "claim_exists": True,
        "formal_check_passed": bool(formal and formal.claim_id == claim_id and
                                    formal.formal_check_status == "FORMAL_CHECK_PASSED"),
        "traceability_approved": bool(trace and trace.claim_id == claim_id and
                                      trace.formal_check_id == formal_check_id and
                                      trace.decision == "APPROVED" and trace.statement_match is True),
        "axiom_audit_complete": bool(audit and audit.formal_check_id == formal_check_id and
                                     audit.status == "AXIOM_AUDIT_COMPLETE"),
        "axiom_policy_approved": bool(audit and audit.policy_status == "AXIOMS_WITHIN_REVIEWED_ALLOWLIST"),
        "reproduction_evidence_present": all(x is not None for x in reproductions),
        "reproduction_matches": bool(reproductions) and all(
            x is not None and x.status == "INDEPENDENT_REPRODUCTION_MATCH" for x in reproductions),
        "kernel_consensus_match": bool(consensus and consensus.status == "KERNEL_CONSENSUS_MATCH"),
        "freshness_current": freshness.get("state") == "CURRENT" and
                             freshness.get("revalidation_queue_state") in {"REVALIDATED", "NOT_REQUIRED"},
        "freshness_digest_bound": isinstance(freshness.get("evidence_sha256"), str) and
                                  len(freshness.get("evidence_sha256", "")) == 64 and
                                  all(c in "0123456789abcdef" for c in freshness.get("evidence_sha256", "").lower()),
    }
    # Bind evidence identities and source/artifact digests, not just statuses.
    source_hash = formal.artifact_sha256 if formal else None
    gates["artifact_digest_consistent"] = bool(
        formal and audit and audit.source_sha256 == source_hash and
        all(x is not None and x.source_sha256 == source_hash for x in reproductions))
    gates["consensus_digest_consistent"] = bool(
        consensus and consensus.source_sha256 == source_hash)
    if trace and formal:
        gates["traceability_artifact_consistent"] = (trace.formal_check_id == formal.id and trace.artifact_sha256 == formal.artifact_sha256)
    else:
        gates["traceability_artifact_consistent"] = False
    blockers = sorted(name for name, passed in gates.items() if not passed)
    environment_ids = sorted({environment for item in reproductions if item
                              for environment in (item.primary_environment_id, item.independent_environment_id)})
    body = {
        "schema": "imia.tectx-evidence-assessment/1.0",
        "claim_id": claim_id,
        "current_claim_state": claims[claim_id].status,
        "evidence_ids": {"formal_check": formal_check_id, "traceability_review": traceability_review_id,
                         "axiom_audit": axiom_audit_id, "reproductions": list(reproduction_ids),
                         "kernel_consensus": kernel_consensus_id},
        "source_sha256": source_hash,
        "environment_ids": environment_ids,
        "freshness": dict(freshness),
        "gates": gates,
        "blockers": blockers,
        "eligible_for_positive_transition": not blockers and len(environment_ids) >= 2,
        "transition_policy": {
            "compiler_success_is_not_claim_truth": True,
            "consensus_is_not_semantic_equivalence": True,
            "human_attestation_required": True,
            "automatic_promotion": False,
        },
    }
    body["assessment_sha256"] = _digest(body)
    return body

def authorize_claim_transition(
    registry: ProofRegistry, assessment: Mapping[str, Any], *,
    decision: str, approval_id: str, reviewer: str, reviewed_at: str, rationale: str,
) -> dict[str, Any]:
    """Apply an explicit reviewer decision to a copied registry after all gates pass."""
    if not isinstance(registry, ProofRegistry) or not isinstance(assessment, Mapping):
        raise TypeError("registry and assessment are required")
    if decision not in TECT_STATES or decision == "PROPOSED":
        raise ValueError("unsupported TECT-X decision")
    for field, value in (("approval_id", approval_id), ("reviewer", reviewer), ("rationale", rationale)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} is required")
    timestamp = _aware(reviewed_at, "reviewed_at")
    if assessment.get("schema") != "imia.tectx-evidence-assessment/1.0":
        raise ValueError("unsupported assessment schema")
    supplied_digest = assessment.get("assessment_sha256")
    body = {k: v for k, v in assessment.items() if k != "assessment_sha256"}
    if not isinstance(supplied_digest, str) or _digest(body) != supplied_digest:
        raise ValueError("assessment digest mismatch")
    claim_id = assessment.get("claim_id")
    evidence_ids = assessment.get("evidence_ids", {})
    if not isinstance(evidence_ids, Mapping):
        raise ValueError("assessment evidence IDs are malformed")
    # Rebuild the assessment from the current registry; a caller cannot forge
    # passing gate booleans and merely recompute the outer digest.
    current = assess_claim_evidence(
        registry, claim_id=claim_id,
        formal_check_id=evidence_ids.get("formal_check"),
        traceability_review_id=evidence_ids.get("traceability_review"),
        axiom_audit_id=evidence_ids.get("axiom_audit"),
        reproduction_ids=tuple(evidence_ids.get("reproductions", ())),
        kernel_consensus_id=evidence_ids.get("kernel_consensus"),
        freshness=assessment.get("freshness", {}),
    )
    if current.get("assessment_sha256") != supplied_digest:
        raise ValueError("assessment does not match current registry evidence")
    if decision in POSITIVE_DECISIONS and current.get("eligible_for_positive_transition") is not True:
        raise ValueError("positive TECT-X transition blocked by evidence gates")
    if decision in NEGATIVE_DECISIONS and not rationale.strip():
        raise ValueError("negative decisions require rationale")
    claim = next((x for x in registry.claims if x.id == claim_id), None)
    if claim is None:
        raise ValueError("assessment claim does not exist in registry")
    if any(x.get("approval_id") == approval_id for x in getattr(registry, "_tectx_approvals", [])):
        raise ValueError("duplicate approval_id")
    updated_claim = replace(claim, status=decision,
                            evidence_ids=tuple(sorted(set(claim.evidence_ids) |
                                {v for v in assessment.get("evidence_ids", {}).values()
                                 if isinstance(v, str)} |
                                set(assessment.get("evidence_ids", {}).get("reproductions", [])))))
    updated_claims = [updated_claim if item.id == claim_id else item for item in registry.claims]
    updated_registry = replace(registry, claims=updated_claims)
    approval = {
        "schema": "imia.tectx-human-approval/1.0", "approval_id": approval_id,
        "claim_id": claim_id, "from_state": claim.status, "to_state": decision,
        "assessment_sha256": supplied_digest, "reviewer": reviewer.strip(),
        "reviewed_at": timestamp, "rationale": rationale.strip(),
        "automatic_promotion": False,
    }
    approval["approval_sha256"] = _digest(approval)
    return {"status": "TECTX_TRANSITION_AUTHORIZED", "registry": updated_registry,
            "approval": approval, "claim_promoted_automatically": False}
