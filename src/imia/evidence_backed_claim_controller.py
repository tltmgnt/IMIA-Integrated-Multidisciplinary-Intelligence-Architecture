"""Evidence-backed adjudication audit and guarded claim-state transitions.

The ledger provides tamper evidence, not authentication or scientific truth.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from imia.campaign_adjudication_audit import (
    AdjudicationLedger, LedgerValidation, EVIDENCE_CHANGED,
)
from imia.cross_campaign_adjudication import adjudicate_cross_campaign_hypothesis
from imia.proof_registry import Claim, ProofRegistry

CONTROLLER_SCHEMA = "imia.evidence-backed-claim-controller.v1"
ALLOWED_TARGET = "UNDER_REVIEW"


def record_adjudication(
    registry: ProofRegistry,
    hypothesis: dict[str, Any],
    review: dict[str, Any] | None,
    ledger: AdjudicationLedger,
) -> dict[str, Any]:
    """Record a valid M77 gate decision and return a copied registry.

    Only PROPOSED -> UNDER_REVIEW is permitted. Reviewer identity remains
    explicitly unauthenticated; the digest is an integrity fingerprint only.
    """
    if not isinstance(registry, ProofRegistry) or not isinstance(ledger, AdjudicationLedger):
        raise TypeError("ProofRegistry and AdjudicationLedger are required")
    gate = adjudicate_cross_campaign_hypothesis(hypothesis, review)
    if gate.get("decision") != "READY_FOR_EXPERT_ADJUDICATION":
        return {"schema": CONTROLLER_SCHEMA, "decision": "BLOCKED",
                "errors": list(gate.get("errors", [])), "gate": gate,
                "registry": None, "ledger_event": None}
    claim_id = hypothesis.get("hypothesis_id")
    claims = {claim.id: claim for claim in registry.claims}
    claim = claims.get(claim_id)
    if claim is None:
        return {"schema": CONTROLLER_SCHEMA, "decision": "BLOCKED",
                "errors": ["hypothesis_id must resolve to a registered proof claim"],
                "gate": gate, "registry": None, "ledger_event": None}
    if claim.status != "PROPOSED":
        return {"schema": CONTROLLER_SCHEMA, "decision": "BLOCKED",
                "errors": ["only a PROPOSED registry claim may enter UNDER_REVIEW"],
                "gate": gate, "registry": None, "ledger_event": None}
    evidence_ids = hypothesis["basis"]["evidence_ids"]
    if not set(evidence_ids).issubset(set(claim.evidence_ids)):
        return {"schema": CONTROLLER_SCHEMA, "decision": "BLOCKED",
                "errors": ["hypothesis evidence is not fully linked to the registered claim"],
                "gate": gate, "registry": None, "ledger_event": None}
    event = ledger.append_adjudication(
        claim_id=claim_id, reviewer=review["reviewer"],
        review_digest=gate["review_digest"], evidence_ids=evidence_ids,
        gate_digest=gate["review_digest"],
    )
    revised = ProofRegistry(
        claims=[Claim(c.id, c.statement,
                      ALLOWED_TARGET if c.id == claim_id else c.status,
                      c.evidence_ids, c.provenance) for c in registry.claims],
        assumptions=list(registry.assumptions),
        dependencies=list(registry.dependencies),
        formal_checks=list(registry.formal_checks),
        traceability_reviews=list(registry.traceability_reviews),
    )
    return {
        "schema": CONTROLLER_SCHEMA, "decision": "RECORDED",
        "claim_id": claim_id, "previous_status": "PROPOSED",
        "proposed_status": ALLOWED_TARGET, "registry": revised,
        "ledger_event": event, "gate": gate,
        "reviewer_identity_authenticated": False,
        "theorem_verified": False, "scientific_independence_established": False,
    }


def assess_evidence_currentness(
    ledger: AdjudicationLedger, claim_id: str, evidence_ids: list[str],
) -> dict[str, Any]:
    """Compare current evidence references with the latest recorded review."""
    if not isinstance(evidence_ids, list) or any(
        not isinstance(item, str) or not item.strip() for item in evidence_ids
    ):
        raise ValueError("evidence_ids must be a list of non-empty strings")
    latest = ledger.latest_adjudication(claim_id)
    if latest is None:
        return {"state": "NO_REVIEW", "re_adjudication_required": True}
    from imia.campaign_evidence_registry import canonical_digest
    current = canonical_digest(sorted(set(evidence_ids)))
    changed = current != latest["evidence_digest"]
    return {
        "state": "STALE" if changed else "CURRENT",
        "reviewed_evidence_digest": latest["evidence_digest"],
        "current_evidence_digest": current,
        "re_adjudication_required": changed,
        "claim_falsity_inferred": False,
    }
