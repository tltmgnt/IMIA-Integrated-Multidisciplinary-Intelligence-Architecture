"""Evidence-backed adjudication audit and guarded claim-state transitions."""
from __future__ import annotations

from typing import Any

from imia.campaign_adjudication_audit import AdjudicationLedger
from imia.campaign_evidence_registry import canonical_digest
from imia.cross_campaign_adjudication import adjudicate_cross_campaign_hypothesis
from imia.proof_registry import Claim, ProofRegistry

CONTROLLER_SCHEMA = "imia.evidence-backed-claim-controller.v2"
ALLOWED_TARGET = "UNDER_REVIEW"


def record_adjudication(
    registry: ProofRegistry,
    hypothesis: dict[str, Any],
    review: dict[str, Any] | None,
    ledger: AdjudicationLedger,
    evidence_versions: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Record M77 approval, binding evidence bytes by caller-supplied SHA-256 digests."""
    if not isinstance(registry, ProofRegistry) or not isinstance(ledger, AdjudicationLedger):
        raise TypeError("ProofRegistry and AdjudicationLedger are required")
    gate = adjudicate_cross_campaign_hypothesis(hypothesis, review)
    if gate.get("decision") != "READY_FOR_EXPERT_ADJUDICATION":
        return {"schema": CONTROLLER_SCHEMA, "decision": "BLOCKED",
                "errors": list(gate.get("errors", [])), "gate": gate,
                "registry": None, "ledger_event": None}
    claim_id = hypothesis.get("hypothesis_id")
    claim = next((item for item in registry.claims if item.id == claim_id), None)
    if claim is None or claim.status != "PROPOSED":
        return {"schema": CONTROLLER_SCHEMA, "decision": "BLOCKED",
                "errors": ["hypothesis must resolve to a registered PROPOSED claim"],
                "gate": gate, "registry": None, "ledger_event": None}
    evidence_ids = hypothesis["basis"]["evidence_ids"]
    if not set(evidence_ids).issubset(set(claim.evidence_ids)):
        return {"schema": CONTROLLER_SCHEMA, "decision": "BLOCKED",
                "errors": ["hypothesis evidence is not fully linked to the registered claim"],
                "gate": gate, "registry": None, "ledger_event": None}
    try:
        event = ledger.append_adjudication(
            claim_id=claim_id, reviewer=review["reviewer"],
            review_digest=gate["review_digest"], evidence_ids=evidence_ids,
            gate_digest=canonical_digest(gate), evidence_versions=evidence_versions,
        )
    except (TypeError, ValueError) as exc:
        return {"schema": CONTROLLER_SCHEMA, "decision": "BLOCKED",
                "errors": [str(exc)], "gate": gate, "registry": None, "ledger_event": None}
    revised = ProofRegistry(
        claims=[Claim(c.id, c.statement, ALLOWED_TARGET if c.id == claim_id else c.status,
                      c.evidence_ids, c.provenance) for c in registry.claims],
        assumptions=list(registry.assumptions), dependencies=list(registry.dependencies),
        formal_checks=list(registry.formal_checks),
        traceability_reviews=list(registry.traceability_reviews),
    )
    return {
        "schema": CONTROLLER_SCHEMA, "decision": "RECORDED",
        "claim_id": claim_id, "previous_status": "PROPOSED",
        "proposed_status": ALLOWED_TARGET, "registry": revised,
        "ledger_event": event, "gate": gate,
        "reviewer_identity_authenticated": False,
        "evidence_version_bound": evidence_versions is not None,
        "theorem_verified": False, "scientific_independence_established": False,
    }


def assess_evidence_currentness(
    ledger: AdjudicationLedger, claim_id: str, evidence_ids: list[str],
    evidence_versions: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Compare current evidence references and, when supplied, content versions."""
    if not isinstance(evidence_ids, list) or any(
        not isinstance(item, str) or not item.strip() for item in evidence_ids
    ):
        raise ValueError("evidence_ids must be a list of non-empty strings")
    latest = ledger.latest_adjudication(claim_id)
    if latest is None:
        return {"state": "NO_REVIEW", "re_adjudication_required": True}
    reference_digest = canonical_digest(sorted(set(evidence_ids)))
    current_versions = None
    if evidence_versions is not None:
        current_versions = AdjudicationLedger._validate_versions(evidence_versions)
        if set(current_versions) != set(evidence_ids):
            raise ValueError("evidence_versions must bind exactly evidence_ids")
    reviewed_versions = latest.get("evidence_versions")
    if reviewed_versions is not None and current_versions is None:
        return {"state": "VERSION_UNVERIFIED", "re_adjudication_required": True}
    if reviewed_versions is None and current_versions is not None:
        return {"state": "VERSION_UNBOUND", "re_adjudication_required": True}
    changed = reference_digest != latest["evidence_digest"]
    if reviewed_versions is not None and current_versions is not None:
        changed = changed or canonical_digest(current_versions) != latest["evidence_version_digest"]
    return {
        "state": "STALE" if changed else "CURRENT",
        "reviewed_evidence_digest": latest["evidence_digest"],
        "current_evidence_digest": reference_digest,
        "reviewed_evidence_version_digest": latest.get("evidence_version_digest"),
        "current_evidence_version_digest": canonical_digest(current_versions) if current_versions else None,
        "re_adjudication_required": changed,
        "claim_falsity_inferred": False,
    }


def record_evidence_change(
    ledger: AdjudicationLedger, claim_id: str,
    evidence_versions: dict[str, str], reason: str,
) -> dict[str, Any]:
    """Append a version-change event; this never upgrades or verifies a claim."""
    return ledger.append_evidence_change(claim_id, evidence_versions, reason)
