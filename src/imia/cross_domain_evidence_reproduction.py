"""Validate independently replayed cross-domain evidence relevance reviews.

This module checks a declared replay of the review-record set. It cannot prove
that an independent operator or implementation actually executed the replay.
"""

from __future__ import annotations  # noqa: I001

from datetime import datetime
from typing import Any

from imia.cross_domain_correspondence import canonical_digest


SCHEMA = "imia.cross-domain-evidence-reproduction.v1"
_REQUIRED = (
    "reproduction_id", "mapping_id", "mapping_digest", "evidence_snapshot_digest",
    "review_set_digest", "replayed_review_set_digest", "output_digest",
    "operator_id", "implementation_id", "environment_id", "executed_at",
    "method", "method_difference", "execution_attestation",
)


def _valid_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def expected_review_set_digest(review_assessment: dict[str, Any]) -> str:
    """Digest the normalized, ordered M66 review records."""
    return canonical_digest(review_assessment["reviewed_evidence"])


def assess_review_reproduction(review_assessment: Any, reproduction: Any) -> dict[str, Any]:
    """Check exact replay bindings and declared independence boundaries."""
    errors: list[str] = []
    if not isinstance(review_assessment, dict):
        return _blocked(["review_assessment must be an M66 assessment object"])
    if review_assessment.get("status") != "UNDER_REVIEW":
        return _blocked(["M66 assessment must be UNDER_REVIEW before replay"])
    if review_assessment.get("evidence_relevance_review_complete") is not True:
        return _blocked(["M66 relevance review must be complete before replay"])
    if (
        not isinstance(review_assessment.get("reviewed_evidence"), list)
        or not review_assessment["reviewed_evidence"]
    ):
        return _blocked(["M66 reviewed_evidence must be nonempty"])
    if not isinstance(reproduction, dict):
        return _blocked(["independent reproduction record must be an object"])

    for field in _REQUIRED:
        value = reproduction.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{field} must be a nonempty string")
    if reproduction.get("executed_at") and not _valid_timestamp(reproduction["executed_at"]):
        errors.append("executed_at must be an ISO-8601 timestamp")
    if reproduction.get("execution_attestation") != "DECLARED_EXECUTED":
        errors.append("execution_attestation must be DECLARED_EXECUTED")
    if reproduction.get("method_difference") == reproduction.get("method"):
        errors.append("method_difference must describe a method distinct from method")

    expected = {
        "mapping_id": review_assessment.get("mapping_id"),
        "mapping_digest": review_assessment.get("mapping_digest"),
        "evidence_snapshot_digest": review_assessment.get("evidence_snapshot_digest"),
    }
    for field, value in expected.items():
        if reproduction.get(field) != value:
            errors.append(f"reproduction has stale or mismatched {field}")

    try:
        expected_digest = expected_review_set_digest(review_assessment)
    except (KeyError, TypeError, ValueError) as exc:
        return _blocked([f"cannot compute M66 review-set digest: {exc}"])
    if reproduction.get("review_set_digest") != expected_digest:
        errors.append("review_set_digest does not match the M66 review set")
    if reproduction.get("replayed_review_set_digest") != expected_digest:
        errors.append("replayed_review_set_digest does not match the M66 review set")
    if reproduction.get("output_digest") != expected_digest:
        errors.append("output_digest does not match the normalized M66 review set")

    reviewer_ids = {
        item.get("reviewer_id") for item in review_assessment["reviewed_evidence"]
        if isinstance(item, dict) and isinstance(item.get("reviewer_id"), str)
    }
    if reproduction.get("operator_id") in reviewer_ids:
        errors.append("reproduction operator must differ from every M66 reviewer")
    if errors:
        return {
            "schema": SCHEMA, "status": "BLOCKED", "errors": errors,
            "reproduction_record_digest": None,
            "independent_execution_verified": False,
            "review_replay_match": False,
            "evidence_support_established": False,
            "equivalence_established": False, "theorem_verified": False,
        }

    return {
        "schema": SCHEMA,
        "status": "REPRODUCED_REVIEW_RECORD",
        "mapping_id": expected["mapping_id"],
        "mapping_digest": expected["mapping_digest"],
        "evidence_snapshot_digest": expected["evidence_snapshot_digest"],
        "review_set_digest": expected_digest,
        "reproduction_id": reproduction["reproduction_id"],
        "operator_id": reproduction["operator_id"],
        "implementation_id": reproduction["implementation_id"],
        "environment_id": reproduction["environment_id"],
        "method": reproduction["method"],
        "method_difference": reproduction["method_difference"],
        "reproduction_record_digest": canonical_digest(reproduction),
        "review_replay_match": True,
        "independent_execution_verified": False,
        "evidence_support_established": False,
        "equivalence_established": False,
        "theorem_verified": False,
        "limitations": [
            (
                "The record asserts that a separate execution occurred; "
                "this validator cannot observe execution."
            ),
            (
                "Distinct operator IDs and implementation labels are declared independence "
                "boundaries, not authenticated facts."
            ),
            (
                "Matching review records reproduces the recorded judgments, "
                "not the underlying scientific evidence."
            ),
            (
                "A reproduced relevance judgment does not establish evidence sufficiency, "
                "entailment, equivalence, or theorem truth."
            ),
        ],
    }


def _blocked(errors: list[str]) -> dict[str, Any]:
    return {
        "schema": SCHEMA, "status": "BLOCKED", "errors": errors,
        "reproduction_record_digest": None,
        "independent_execution_verified": False,
        "review_replay_match": False,
        "evidence_support_established": False,
        "equivalence_established": False, "theorem_verified": False,
    }
