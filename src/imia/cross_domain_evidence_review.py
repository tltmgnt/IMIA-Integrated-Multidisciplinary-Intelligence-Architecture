"""Human review of evidence relevance for explicit cross-domain mappings.

A review records a domain expert's assessment; it never establishes scientific
support, equivalence, or theorem validity automatically.
"""

from __future__ import annotations  # noqa: I001

from datetime import datetime
from typing import Any

from imia.cross_domain_correspondence import canonical_digest


SCHEMA = "imia.cross-domain-evidence-review.v1"
_ALLOWED_VERDICTS = {"RELEVANT", "NOT_RELEVANT", "UNCERTAIN"}
_REQUIRED_TEXT = (
    "mapping_id", "mapping_digest", "evidence_snapshot_digest", "evidence_id",
    "evidence_digest", "verdict", "reviewer_id", "reviewed_at", "rationale",
)


def _timestamp(value: str) -> bool:
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return False
    return True


def validate_relevance_review(review: Any) -> tuple[str, ...]:
    """Validate a human-authored review record without judging its conclusion."""
    if not isinstance(review, dict):
        return ("review must be a JSON object",)
    errors = []
    for key in _REQUIRED_TEXT:
        if not isinstance(review.get(key), str) or not review[key].strip():
            errors.append(f"{key} must be a nonempty string")
    verdict = review.get("verdict")
    if isinstance(verdict, str) and verdict not in _ALLOWED_VERDICTS:
        errors.append("verdict must be RELEVANT, NOT_RELEVANT, or UNCERTAIN")
    timestamp = review.get("reviewed_at")
    if isinstance(timestamp, str) and timestamp.strip() and not _timestamp(timestamp):
        errors.append("reviewed_at must be an ISO-8601 timestamp")
    try:
        canonical_digest(review)
    except (TypeError, ValueError):
        errors.append("review must contain canonical JSON-compatible values")
    return tuple(errors)


def assess_evidence_relevance(mapping_assessment: Any, reviews: Any) -> dict[str, Any]:
    """Check reviewer records against the exact M65 mapping/evidence snapshot."""
    errors: list[str] = []
    if not isinstance(mapping_assessment, dict):
        return _blocked(["mapping_assessment must be an M65 assessment object"])
    if mapping_assessment.get("status") != "PROPOSED":
        return _blocked(["M65 evidence resolution must be PROPOSED before review"])
    mapping = mapping_assessment.get("mapping")
    if not isinstance(mapping, dict) or mapping.get("status") != "PROPOSED":
        return _blocked(["M64 mapping assessment is missing or blocked"])
    expected_mapping_id = mapping.get("mapping_id")
    expected_mapping_digest = mapping.get("mapping_digest")
    expected_snapshot = mapping_assessment.get("evidence_snapshot_digest")
    evidence = mapping_assessment.get("resolved_evidence")
    if not isinstance(evidence, list) or not evidence:
        return _blocked(["M65 must resolve at least one evidence record"])
    if not isinstance(expected_snapshot, str) or not expected_snapshot:
        return _blocked(["M65 evidence snapshot digest is missing"])
    if canonical_digest(evidence) != expected_snapshot:
        return _blocked(["M65 evidence snapshot digest does not match resolved records"])
    if not isinstance(reviews, list):
        return _blocked(["reviews must be a list"])

    expected = {item.get("evidence_id"): item for item in evidence
                if isinstance(item, dict) and isinstance(item.get("evidence_id"), str)}
    seen: set[str] = set()
    accepted: list[dict[str, str]] = []
    for index, review in enumerate(reviews):
        issues = validate_relevance_review(review)
        if issues:
            errors.extend(f"review[{index}]: {issue}" for issue in issues)
            continue
        evidence_id = review["evidence_id"]
        if evidence_id in seen:
            errors.append(f"duplicate review for evidence {evidence_id}")
            continue
        seen.add(evidence_id)
        source = expected.get(evidence_id)
        if source is None:
            errors.append(f"review references evidence outside the M65 snapshot: {evidence_id}")
            continue
        bindings = {
            "mapping_id": expected_mapping_id,
            "mapping_digest": expected_mapping_digest,
            "evidence_snapshot_digest": expected_snapshot,
            "evidence_digest": source.get("record_digest"),
        }
        for field, value in bindings.items():
            if review.get(field) != value:
                errors.append(f"review {evidence_id} has stale or mismatched {field}")
        accepted.append({
            "evidence_id": evidence_id,
            "verdict": review["verdict"],
            "reviewer_id": review["reviewer_id"],
            "review_digest": canonical_digest(review),
        })

    missing = sorted(set(expected) - seen)
    if missing:
        errors.append("missing human relevance reviews: " + ", ".join(missing))
    if errors:
        return {
            "schema": SCHEMA, "status": "BLOCKED", "reviewed_evidence": accepted,
            "missing_evidence_ids": missing, "errors": errors,
            "evidence_relevance_review_complete": False,
            "evidence_support_established": False,
            "equivalence_established": False, "theorem_verified": False,
        }

    verdicts = [item["verdict"] for item in accepted]
    if all(value == "RELEVANT" for value in verdicts):
        outcome = "ALL_REVIEWED_RELEVANT"
    elif all(value == "NOT_RELEVANT" for value in verdicts):
        outcome = "ALL_REVIEWED_NOT_RELEVANT"
    elif all(value == "UNCERTAIN" for value in verdicts):
        outcome = "ALL_REVIEWED_UNCERTAIN"
    else:
        outcome = "MIXED_REVIEW"
    return {
        "schema": SCHEMA,
        "status": "UNDER_REVIEW",
        "mapping_id": expected_mapping_id,
        "mapping_digest": expected_mapping_digest,
        "evidence_snapshot_digest": expected_snapshot,
        "reviewed_evidence": accepted,
        "review_outcome": outcome,
        "evidence_relevance_review_complete": True,
        "evidence_support_established": False,
        "equivalence_established": False,
        "theorem_verified": False,
        "limitations": [
            (
                "Reviewer verdicts are recorded assertions, "
                "not independently authenticated identities."
            ),
            (
                "RELEVANT means the reviewer judged the record pertinent; "
                "it does not mean the record supports the mapping."
            ),
            "Conflicting, negative, or uncertain reviews require further adjudication.",
            "No scientific claim is promoted and no theorem or equivalence is established.",
        ],
    }


def _blocked(errors: list[str]) -> dict[str, Any]:
    return {
        "schema": SCHEMA, "status": "BLOCKED", "reviewed_evidence": [],
        "errors": errors, "evidence_relevance_review_complete": False,
        "evidence_support_established": False,
        "equivalence_established": False, "theorem_verified": False,
    }
