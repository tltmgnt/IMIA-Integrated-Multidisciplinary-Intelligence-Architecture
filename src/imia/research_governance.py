"""TGA and TECT-X orchestration for proof-dependency changes.

This layer connects dependency impact to structural reassessment and a governed
claim-review queue. It proposes review actions; it never infers truth or
automatically promotes a mathematical claim.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from imia.proof_registry import (
    CLAIM_STATES,
    Claim,
    ProofRegistry,
)
from imia.topology import compare_topology


def reassess_dependency_change(
    registry: ProofRegistry,
    changed_artifact_id: str,
    *,
    observed_system: Any | None = None,
    target_system: Any | None = None,
) -> dict[str, object]:
    """Connect dependency impact to TGA and produce a TECT-X review queue.

    If structural reassessment is requested, both observed and target
    ScientificSystem objects must be supplied. The original registry is never
    mutated.
    """
    if (observed_system is None) != (target_system is None):
        raise ValueError("observed_system and target_system must be supplied together")
    errors = registry.validate()
    if errors:
        raise ValueError("invalid proof registry: " + "; ".join(errors))

    impact = registry.invalidation_report(changed_artifact_id)
    revised = registry.invalidate_downstream(changed_artifact_id)
    reopened = set(impact["claims_to_reopen"])
    review_queue = [
        {
            "claim_id": claim.id,
            "previous_state": claim.status,
            "proposed_state": "UNDER_REVIEW",
            "reason": f"upstream dependency changed: {changed_artifact_id}",
            "evidence_preserved": list(claim.evidence_ids),
            "human_review_required": True,
        }
        for claim in sorted(registry.claims, key=lambda item: item.id)
        if claim.id in reopened
    ]

    tga = None
    if observed_system is not None:
        observed_errors = observed_system.validate()
        target_errors = target_system.validate()
        if observed_errors or target_errors:
            raise ValueError(
                "invalid scientific system: "
                + "; ".join(observed_errors + target_errors)
            )
        tga = compare_topology(observed_system, target_system)

    return {
        "schema_version": "1.0",
        "changed_artifact_id": changed_artifact_id,
        "dependency_impact": impact,
        "tga_reassessment": tga,
        "tect_x": {
            "decision": "REASSESSMENT_REQUIRED",
            "claim_review_queue": review_queue,
            "automatic_promotion": False,
            "human_approval_required": True,
        },
        "revised_registry": revised.to_dict(),
        "original_registry_preserved": True,
    }


def govern_claim_transition(
    registry: ProofRegistry,
    claim_id: str,
    new_state: str,
    *,
    evidence_ids: tuple[str, ...] = (),
    reviewer: str | None = None,
    verification_record_id: str | None = None,
    rationale: str = "",
) -> ProofRegistry:
    """Return a revised registry after TECT-X transition-gate checks.

    SUPPORTED and REPRODUCED require evidence, a named reviewer, a verification
    record, and non-empty rationale. These are governance prerequisites, not
    proof that the claim is mathematically true.
    """
    if new_state not in CLAIM_STATES:
        raise ValueError(f"unknown claim state: {new_state}")
    if registry.validate():
        raise ValueError("proof registry must validate before transition")
    matches = [claim for claim in registry.claims if claim.id == claim_id]
    if len(matches) != 1:
        raise KeyError(f"unknown claim: {claim_id}")
    if new_state in {"SUPPORTED", "REPRODUCED"}:
        if not evidence_ids:
            raise ValueError("supported/reproduced claims require evidence IDs")
        if not reviewer or not reviewer.strip():
            raise ValueError("supported/reproduced claims require a reviewer")
        if not verification_record_id or not verification_record_id.strip():
            raise ValueError("supported/reproduced claims require a verification record")
        if not rationale.strip():
            raise ValueError("supported/reproduced claims require a rationale")

    revised_claims = []
    for claim in registry.claims:
        if claim.id == claim_id:
            provenance = claim.provenance
            if verification_record_id:
                provenance = provenance + (f"verification:{verification_record_id}",)
            if reviewer:
                provenance = provenance + (f"reviewer:{reviewer}",)
            revised_claims.append(
                Claim(
                    id=claim.id,
                    statement=claim.statement,
                    status=new_state,
                    evidence_ids=tuple(evidence_ids) or claim.evidence_ids,
                    provenance=provenance,
                )
            )
        else:
            revised_claims.append(claim)
    return ProofRegistry(
        claims=revised_claims,
        assumptions=list(registry.assumptions),
        dependencies=list(registry.dependencies),
    )
