"""Human-review-backed gate for cross-campaign research hypotheses.

The gate checks the presence and consistency of review artifacts. It does not
authenticate reviewers, establish scientific independence, or prove a theorem.
"""
from __future__ import annotations

from typing import Any

from imia.campaign_evidence_registry import canonical_digest

REVIEW_SCHEMA = "imia.cross-campaign-adjudication-review.v1"
GATE_SCHEMA = "imia.cross-campaign-adjudication-gate.v1"


def adjudicate_cross_campaign_hypothesis(
    hypothesis: dict[str, Any],
    review: dict[str, Any] | None,
) -> dict[str, Any]:
    """Evaluate whether a proposed shared-structure hypothesis may enter review.

    Advancement is limited to PROPOSED -> UNDER_REVIEW. No supported,
    reproduced, or theorem-verified state can be issued by this gate.
    """
    errors: list[str] = []
    basis = hypothesis.get("basis") if isinstance(hypothesis, dict) else None
    if not isinstance(hypothesis, dict):
        errors.append("hypothesis must be an object")
    elif hypothesis.get("status") != "PROPOSED":
        errors.append("only PROPOSED hypotheses may enter this gate")
    elif hypothesis.get("kind") != "CROSS_CAMPAIGN_STRUCTURE":
        errors.append("gate accepts only cross-campaign structure hypotheses")
    if not isinstance(basis, dict):
        errors.append("hypothesis basis is missing or invalid")
        basis = {}

    campaigns = basis.get("campaigns", [])
    run_ids = basis.get("run_ids", [])
    evidence_ids = basis.get("evidence_ids", [])
    if not isinstance(campaigns, list) or len(set(campaigns)) < 2:
        errors.append("at least two distinct campaigns are required")
        campaigns = campaigns if isinstance(campaigns, list) else []
    if not isinstance(run_ids, list) or not run_ids or any(not isinstance(x, str) or not x for x in run_ids):
        errors.append("supporting primary run_ids are required")
        run_ids = run_ids if isinstance(run_ids, list) else []
    if not isinstance(evidence_ids, list) or not evidence_ids or any(not isinstance(x, str) or not x for x in evidence_ids):
        errors.append("linked evidence_ids are required")
        evidence_ids = evidence_ids if isinstance(evidence_ids, list) else []

    reproduction = basis.get("reproduction_assurance", {})
    if not isinstance(reproduction, dict) or reproduction.get("state") != "MATCHED_OUTPUT":
        errors.append("all supporting primary runs must have MATCHED_OUTPUT reproduction assurance")
    elif reproduction.get("scientific_independence_established") is not False:
        errors.append("reproduction metadata must not claim scientific independence")
    else:
        reproduced = {
            item.get("run_id") for item in reproduction.get("runs", [])
            if isinstance(item, dict) and item.get("state") == "MATCHED_OUTPUT"
        }
        if set(run_ids) - reproduced:
            errors.append("every supporting primary run must have a matched reproduction")

    if not isinstance(review, dict):
        errors.append("human adjudication review artifact is required")
        review = {}
    if review.get("schema") != REVIEW_SCHEMA:
        errors.append("unsupported review schema")
    for field in ("review_id", "reviewer", "review_record_id", "reviewed_at"):
        if not isinstance(review.get(field), str) or not review[field].strip():
            errors.append(f"review {field} is required")
    if review.get("scope_equivalence") != "APPROVED":
        errors.append("explicit scope-equivalence approval is required")
    if review.get("definitions_audited") is not True:
        errors.append("domain definitions must be audited")
    if review.get("adversarial_review_completed") is not True:
        errors.append("adversarial review must be completed")
    reviewed_campaigns = review.get("reviewed_campaigns")
    if not isinstance(reviewed_campaigns, list) or set(campaigns) - set(reviewed_campaigns):
        errors.append("review must cover every supporting campaign")
    reviewed_evidence = review.get("reviewed_evidence_ids")
    if not isinstance(reviewed_evidence, list) or set(evidence_ids) - set(reviewed_evidence):
        errors.append("review must cover every linked evidence item")

    approved = not errors
    result = {
        "schema": GATE_SCHEMA,
        "hypothesis_id": hypothesis.get("hypothesis_id") if isinstance(hypothesis, dict) else None,
        "decision": "READY_FOR_EXPERT_ADJUDICATION" if approved else "BLOCKED",
        "previous_status": hypothesis.get("status") if isinstance(hypothesis, dict) else None,
        "proposed_status": "UNDER_REVIEW" if approved else "PROPOSED",
        "errors": errors,
        "checks": {
            "minimum_distinct_campaigns": len(set(campaigns)) >= 2,
            "all_supporting_runs_reproduced": not any(
                "MATCHED_OUTPUT" in error or "matched reproduction" in error for error in errors
            ),
            "scope_equivalence_reviewed": review.get("scope_equivalence") == "APPROVED",
            "definitions_audited": review.get("definitions_audited") is True,
            "adversarial_review_completed": review.get("adversarial_review_completed") is True,
            "review_covers_campaigns": isinstance(reviewed_campaigns, list)
                and set(campaigns).issubset(set(reviewed_campaigns)),
            "review_covers_evidence": isinstance(reviewed_evidence, list)
                and set(evidence_ids).issubset(set(reviewed_evidence)),
        },
        "review_digest": canonical_digest(review) if review else None,
        "mutated_input": False,
        "theorem_verified": False,
        "scientific_independence_established": False,
        "limitations": [
            "Review metadata is not cryptographic reviewer authentication.",
            "A matched execution output is not scientific validation.",
            "UNDER_REVIEW is not SUPPORTED, REPRODUCED, or theorem proof.",
            "A domain expert must independently assess the underlying mathematical claim.",
        ],
    }
    return result
