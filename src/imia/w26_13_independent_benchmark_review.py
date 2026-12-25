"""Independent benchmark review and reproduction evidence contracts.

Records bind reviewer declarations and reproduction reports to exact W26.11
release and W26.12 evaluation digests. They do not authenticate people,
organizations, signatures, execution, source provenance, or scientific truth.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from imia.w26_11_benchmark_release import verify_benchmark_release_manifest

REVIEW_SCHEMA = "imia.w26-13-benchmark-review-attestation.v1"
REVIEW_SET_SCHEMA = "imia.w26-13-benchmark-review-set.v1"
REPRODUCTION_SCHEMA = "imia.w26-13-independent-reproduction.v1"
REQUIRED_REVIEW_SCOPES = frozenset({
    "source_and_license_review", "split_and_leakage_review",
    "preregistration_review", "candidate_and_baseline_fairness_review",
    "analysis_plan_review", "artifact_completeness_review",
})
VALID_SCOPE_RESULTS = frozenset({"pass", "fail", "not_assessed"})
VALID_REPRODUCTION_OUTCOMES = frozenset({"exact_reproduction", "discrepancy", "blocked"})


class BenchmarkReviewError(ValueError):
    """Raised when a benchmark review or reproduction record is invalid."""


def _canonical_bytes(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise BenchmarkReviewError(f"value is not canonical JSON: {exc}") from exc


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BenchmarkReviewError(f"{field} must be a non-empty string")
    return value.strip()


def _timestamp(value: Any, field: str) -> str:
    value = _text(value, field)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise BenchmarkReviewError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise BenchmarkReviewError(f"{field} must include a timezone")
    return value


def _verified_release(manifest: Mapping[str, Any], artifact_bytes: Mapping[str, bytes]) -> dict[str, Any]:
    result = verify_benchmark_release_manifest(manifest, artifact_bytes)
    if not result.get("valid"):
        raise BenchmarkReviewError("benchmark release verification failed: " + "; ".join(result.get("errors", [])))
    return result


def create_review_attestation(*, manifest: Mapping[str, Any], artifact_bytes: Mapping[str, bytes],
                              reviewer_id: str, reviewer_affiliation: str, reviewer_role: str,
                              reviewed_utc: str, conflict_status: str,
                              scope_results: Mapping[str, str], findings: Sequence[str] = ()) -> dict[str, Any]:
    """Create a reviewer-declared, release-bound attestation; identity is not authenticated."""
    verification = _verified_release(manifest, artifact_bytes)
    reviewer_id = _text(reviewer_id, "reviewer_id")
    reviewer_affiliation = _text(reviewer_affiliation, "reviewer_affiliation")
    reviewer_role = _text(reviewer_role, "reviewer_role")
    reviewed_utc = _timestamp(reviewed_utc, "reviewed_utc")
    if conflict_status not in {"none_declared", "conflict_declared", "unknown"}:
        raise BenchmarkReviewError("conflict_status is not supported")
    if not isinstance(scope_results, Mapping) or set(scope_results) != REQUIRED_REVIEW_SCOPES:
        raise BenchmarkReviewError("scope_results must cover every required review scope")
    scopes = {}
    for scope, result in scope_results.items():
        if result not in VALID_SCOPE_RESULTS:
            raise BenchmarkReviewError(f"invalid result for review scope {scope!r}")
        scopes[scope] = result
    if not isinstance(findings, Sequence) or isinstance(findings, (str, bytes)):
        raise BenchmarkReviewError("findings must be a sequence of strings")
    record = {
        "schema": REVIEW_SCHEMA, "release_id": manifest["release_id"],
        "manifest_sha256": verification["manifest_sha256"],
        "reviewer_id": reviewer_id, "reviewer_affiliation": reviewer_affiliation,
        "reviewer_role": reviewer_role, "reviewed_utc": reviewed_utc,
        "conflict_status": conflict_status, "scope_results": dict(sorted(scopes.items())),
        "findings": [_text(item, "finding") for item in findings],
        "identity_authenticated": False, "independence_authenticated": False,
        "source_authenticity_verified": False,
    }
    record["attestation_sha256"] = _digest(record)
    return record


def verify_review_attestation(attestation: Mapping[str, Any], *, manifest_sha256: str) -> dict[str, Any]:
    if not isinstance(attestation, Mapping):
        return {"valid": False, "errors": ["attestation must be a mapping"]}
    payload = dict(attestation)
    claimed = payload.pop("attestation_sha256", None)
    errors = []
    try:
        actual = _digest(payload)
    except BenchmarkReviewError as exc:
        return {"valid": False, "errors": [str(exc)]}
    if claimed != actual:
        errors.append("attestation digest mismatch")
    if attestation.get("schema") != REVIEW_SCHEMA:
        errors.append("unsupported review attestation schema")
    if attestation.get("manifest_sha256") != manifest_sha256:
        errors.append("review attestation is bound to a different release")
    scopes = attestation.get("scope_results")
    if not isinstance(scopes, Mapping) or set(scopes) != REQUIRED_REVIEW_SCOPES:
        errors.append("review attestation has incomplete scope coverage")
    return {"valid": not errors, "errors": errors, "attestation_sha256": actual,
            "identity_authenticated": False, "independence_authenticated": False}


def evaluate_review_set(*, manifest: Mapping[str, Any], artifact_bytes: Mapping[str, bytes],
                        attestations: Sequence[Mapping[str, Any]], minimum_reviewers: int = 2) -> dict[str, Any]:
    """Summarize declared reviews; distinct IDs/affiliations do not prove independence."""
    verification = _verified_release(manifest, artifact_bytes)
    if isinstance(minimum_reviewers, bool) or not isinstance(minimum_reviewers, int) or minimum_reviewers < 2:
        raise BenchmarkReviewError("minimum_reviewers must be an integer of at least two")
    if not isinstance(attestations, Sequence) or isinstance(attestations, (str, bytes)):
        raise BenchmarkReviewError("attestations must be a sequence")
    errors, ids, affiliations, valid = [], set(), set(), []
    for index, item in enumerate(attestations):
        check = verify_review_attestation(item, manifest_sha256=verification["manifest_sha256"])
        if not check["valid"]:
            errors.extend(f"attestations[{index}]: {e}" for e in check["errors"])
            continue
        rid, affiliation = item["reviewer_id"], item["reviewer_affiliation"]
        if rid in ids:
            errors.append(f"duplicate reviewer_id: {rid!r}")
        if affiliation in affiliations:
            errors.append(f"duplicate reviewer_affiliation: {affiliation!r}")
        ids.add(rid)
        affiliations.add(affiliation)
        valid.append(item)
    if len(valid) < minimum_reviewers:
        errors.append("insufficient valid reviewer attestations")
    for index, item in enumerate(valid):
        if item.get("conflict_status") != "none_declared":
            errors.append(f"reviewer {index} has unresolved conflict status")
        scopes = item["scope_results"]
        failed = [name for name, result in scopes.items() if result != "pass"]
        if failed:
            errors.append(f"reviewer {index} has non-passing scopes: {sorted(failed)}")
    report = {
        "schema": REVIEW_SET_SCHEMA, "release_id": manifest["release_id"],
        "manifest_sha256": verification["manifest_sha256"], "reviewer_count": len(valid),
        "attestation_digests": sorted(x["attestation_sha256"] for x in valid),
        "declared_review_complete": not errors, "errors": errors,
        "identity_authenticated": False, "reviewer_independence_established": False,
        "conflict_free_status_verified": False, "source_authenticity_verified": False,
        "scientific_validity_established": False,
    }
    report["review_set_sha256"] = _digest(report)
    return report


def create_reproduction_receipt(*, manifest: Mapping[str, Any], artifact_bytes: Mapping[str, bytes],
                                 evaluation_report: Mapping[str, Any], reproducer_id: str,
                                 reproducer_affiliation: str, executed_utc: str, command: str,
                                 outcome: str, reproduced_evaluation_sha256: str | None,
                                 discrepancy_summary: str = "") -> dict[str, Any]:
    """Bind a declared rerun to exact release, evaluation and environment digests."""
    verification = _verified_release(manifest, artifact_bytes)
    if not isinstance(evaluation_report, Mapping):
        raise BenchmarkReviewError("evaluation_report must be a mapping")
    if evaluation_report.get("manifest_sha256") != verification["manifest_sha256"]:
        raise BenchmarkReviewError("evaluation report is bound to a different release")
    evaluation_digest = evaluation_report.get("evaluation_sha256")
    if not isinstance(evaluation_digest, str) or not evaluation_digest:
        raise BenchmarkReviewError("evaluation report has no evaluation_sha256")
    records = {x["role"]: x for x in manifest["artifacts"] if isinstance(x, Mapping)}
    environment = records.get("environment_lock")
    if environment is None:
        raise BenchmarkReviewError("release has no environment_lock artifact")
    if hashlib.sha256(artifact_bytes[environment["artifact_id"]]).hexdigest() != environment["sha256"]:
        raise BenchmarkReviewError("environment lock bytes do not match release")
    reproducer_id = _text(reproducer_id, "reproducer_id")
    reproducer_affiliation = _text(reproducer_affiliation, "reproducer_affiliation")
    executed_utc = _timestamp(executed_utc, "executed_utc")
    command = _text(command, "command")
    if outcome not in VALID_REPRODUCTION_OUTCOMES:
        raise BenchmarkReviewError("unsupported reproduction outcome")
    if outcome == "exact_reproduction":
        if reproduced_evaluation_sha256 != evaluation_digest:
            raise BenchmarkReviewError("exact reproduction requires a matching evaluation digest")
        if discrepancy_summary:
            raise BenchmarkReviewError("exact reproduction cannot include a discrepancy summary")
    elif outcome == "discrepancy":
        if not isinstance(discrepancy_summary, str) or not discrepancy_summary.strip():
            raise BenchmarkReviewError("discrepancy outcome requires a summary")
    elif reproduced_evaluation_sha256 is not None:
        raise BenchmarkReviewError("blocked reproduction cannot claim an evaluation digest")
    receipt = {
        "schema": REPRODUCTION_SCHEMA, "release_id": manifest["release_id"],
        "manifest_sha256": verification["manifest_sha256"], "evaluation_sha256": evaluation_digest,
        "environment_lock_sha256": environment["sha256"], "reproducer_id": reproducer_id,
        "reproducer_affiliation": reproducer_affiliation, "executed_utc": executed_utc,
        "command": command, "outcome": outcome,
        "reproduced_evaluation_sha256": reproduced_evaluation_sha256,
        "discrepancy_summary": discrepancy_summary, "digest_match": outcome == "exact_reproduction",
        "execution_authenticated": False, "environment_provisioning_authenticated": False,
        "reviewer_independence_established": False, "scientific_truth_established": False,
    }
    receipt["receipt_sha256"] = _digest(receipt)
    return receipt


def verify_reproduction_receipt(receipt: Mapping[str, Any], *, manifest_sha256: str,
                                evaluation_sha256: str) -> dict[str, Any]:
    if not isinstance(receipt, Mapping):
        return {"valid": False, "errors": ["receipt must be a mapping"]}
    payload = dict(receipt)
    claimed = payload.pop("receipt_sha256", None)
    errors = []
    try:
        actual = _digest(payload)
    except BenchmarkReviewError as exc:
        return {"valid": False, "errors": [str(exc)]}
    if claimed != actual:
        errors.append("receipt digest mismatch")
    if receipt.get("schema") != REPRODUCTION_SCHEMA:
        errors.append("unsupported reproduction receipt schema")
    if receipt.get("manifest_sha256") != manifest_sha256:
        errors.append("receipt is bound to a different release")
    if receipt.get("evaluation_sha256") != evaluation_sha256:
        errors.append("receipt is bound to a different evaluation")
    if receipt.get("outcome") == "exact_reproduction" and receipt.get("reproduced_evaluation_sha256") != evaluation_sha256:
        errors.append("exact reproduction digest does not match evaluation")
    return {"valid": not errors, "errors": errors, "receipt_sha256": actual,
            "execution_authenticated": False, "reviewer_independence_established": False}
