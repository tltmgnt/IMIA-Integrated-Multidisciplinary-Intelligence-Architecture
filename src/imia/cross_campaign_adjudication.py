"""Human-review-backed gate for cross-campaign research hypotheses."""
from __future__ import annotations
from typing import Any
from imia.campaign_evidence_registry import canonical_digest

REVIEW_SCHEMA = "imia.cross-campaign-adjudication-review.v1"
GATE_SCHEMA = "imia.cross-campaign-adjudication-gate.v1"


def _string_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) and item.strip() for item in value)


def adjudicate_cross_campaign_hypothesis(
    hypothesis: dict[str, Any], review: dict[str, Any] | None,
) -> dict[str, Any]:
    """Evaluate entry to expert review; never issue scientific acceptance."""
    errors: list[str] = []
    valid_hypothesis = isinstance(hypothesis, dict)
    basis = hypothesis.get("basis") if valid_hypothesis else None
    if not valid_hypothesis:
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
    campaigns_ok = _string_list(campaigns) and len(set(campaigns)) >= 2
    runs_ok = _string_list(run_ids) and bool(run_ids)
    evidence_ok = _string_list(evidence_ids) and bool(evidence_ids)
    if not campaigns_ok:
        errors.append("at least two distinct campaign identifiers are required")
    if not runs_ok:
        errors.append("supporting primary run_ids are required")
    if not evidence_ok:
        errors.append("linked evidence_ids are required")
    campaigns = campaigns if _string_list(campaigns) else []
    run_ids = run_ids if _string_list(run_ids) else []
    evidence_ids = evidence_ids if _string_list(evidence_ids) else []

    reproduction = basis.get("reproduction_assurance", {})
    reproduction_ok = isinstance(reproduction, dict) and reproduction.get("state") == "MATCHED_OUTPUT"
    if not reproduction_ok:
        errors.append("all supporting primary runs must have MATCHED_OUTPUT reproduction assurance")
    elif reproduction.get("scientific_independence_established") is not False:
        errors.append("reproduction metadata must not claim scientific independence")
        reproduction_ok = False
    else:
        reproduction_runs = reproduction.get("runs", [])
        reproduced = {
            item.get("run_id") for item in reproduction_runs
            if isinstance(item, dict) and item.get("state") == "MATCHED_OUTPUT"
            and isinstance(item.get("run_id"), str)
        } if isinstance(reproduction_runs, list) else set()
        if not set(run_ids).issubset(reproduced):
            errors.append("every supporting primary run must have a matched reproduction")
            reproduction_ok = False

    if not isinstance(review, dict):
        errors.append("human adjudication review artifact is required")
        review = {}
    review_valid = review.get("schema") == REVIEW_SCHEMA
    if not review_valid:
        errors.append("unsupported review schema")
    for field in ("review_id", "reviewer", "review_record_id", "reviewed_at"):
        if not isinstance(review.get(field), str) or not review[field].strip():
            errors.append(f"review {field} is required")
    scope_ok = review.get("scope_equivalence") == "APPROVED"
    definitions_ok = review.get("definitions_audited") is True
    adversarial_ok = review.get("adversarial_review_completed") is True
    if not scope_ok:
        errors.append("explicit scope-equivalence approval is required")
    if not definitions_ok:
        errors.append("domain definitions must be audited")
    if not adversarial_ok:
        errors.append("adversarial review must be completed")
    reviewed_campaigns = review.get("reviewed_campaigns")
    campaign_coverage = _string_list(reviewed_campaigns) and set(campaigns).issubset(set(reviewed_campaigns))
    reviewed_evidence = review.get("reviewed_evidence_ids")
    evidence_coverage = _string_list(reviewed_evidence) and set(evidence_ids).issubset(set(reviewed_evidence))
    if not campaign_coverage:
        errors.append("review must cover every supporting campaign")
    if not evidence_coverage:
        errors.append("review must cover every linked evidence item")

    approved = not errors
    try:
        review_digest = canonical_digest(review) if review else None
    except (TypeError, ValueError):
        review_digest = None
        errors.append("review artifact must contain canonical JSON data")
        approved = False
    return {
        "schema": GATE_SCHEMA,
        "hypothesis_id": hypothesis.get("hypothesis_id") if valid_hypothesis else None,
        "decision": "READY_FOR_EXPERT_ADJUDICATION" if approved else "BLOCKED",
        "previous_status": hypothesis.get("status") if valid_hypothesis else None,
        "proposed_status": "UNDER_REVIEW" if approved else (hypothesis.get("status", "PROPOSED") if valid_hypothesis else "PROPOSED"),
        "errors": errors,
        "checks": {
            "minimum_distinct_campaigns": campaigns_ok,
            "all_supporting_runs_reproduced": reproduction_ok,
            "scope_equivalence_reviewed": scope_ok,
            "definitions_audited": definitions_ok,
            "adversarial_review_completed": adversarial_ok,
            "review_covers_campaigns": campaign_coverage,
            "review_covers_evidence": evidence_coverage,
            "review_schema_valid": review_valid,
        },
        "review_digest": review_digest,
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
