from __future__ import annotations

import json

import pytest

from imia.w26_11_benchmark_release import REQUIRED_ROLES, build_benchmark_release_manifest
from imia.w26_13_independent_benchmark_review import (
    BenchmarkReviewError,
    create_reproduction_receipt,
    create_review_attestation,
    evaluate_review_set,
    verify_reproduction_receipt,
)

NOW = "2026-12-25T12:00:00Z"
SCOPES = {
    "source_and_license_review": "pass",
    "split_and_leakage_review": "pass",
    "preregistration_review": "pass",
    "candidate_and_baseline_fairness_review": "pass",
    "analysis_plan_review": "pass",
    "artifact_completeness_review": "pass",
}


def frozen_release():
    contents = {role: json.dumps({"role": role}, sort_keys=True).encode()
                for role in REQUIRED_ROLES}
    artifacts = [{
        "artifact_id": f"artifact-{role}", "role": role, "version": "1",
        "source_reference": f"source:{role}", "license_id": "license:test",
        "content": raw,
    } for role, raw in contents.items()]
    manifest = build_benchmark_release_manifest(
        release_id="release-test", version="1", created_utc=NOW, artifacts=artifacts
    )
    return manifest, {f"artifact-{role}": raw for role, raw in contents.items()}


def attestation(manifest, raw, reviewer, affiliation):
    return create_review_attestation(
        manifest=manifest, artifact_bytes=raw, reviewer_id=reviewer,
        reviewer_affiliation=affiliation, reviewer_role="external_reviewer",
        reviewed_utc=NOW, conflict_status="none_declared",
        scope_results=SCOPES, findings=[],
    )


def test_review_set_requires_two_distinct_declared_reviewers_and_scopes():
    manifest, raw = frozen_release()
    result = evaluate_review_set(
        manifest=manifest, artifact_bytes=raw,
        attestations=[
            attestation(manifest, raw, "reviewer-a", "institution-a"),
            attestation(manifest, raw, "reviewer-b", "institution-b"),
        ],
    )
    assert result["declared_review_complete"] is True
    assert result["reviewer_count"] == 2
    assert result["reviewer_independence_established"] is False
    assert result["identity_authenticated"] is False


def test_review_set_rejects_duplicate_reviewer_and_affiliation():
    manifest, raw = frozen_release()
    result = evaluate_review_set(
        manifest=manifest, artifact_bytes=raw,
        attestations=[
            attestation(manifest, raw, "reviewer-a", "institution-a"),
            attestation(manifest, raw, "reviewer-a", "institution-b"),
        ],
    )
    assert result["declared_review_complete"] is False
    assert any("duplicate reviewer_id" in error for error in result["errors"])


def test_review_set_rejects_unresolved_conflict_and_failed_scope():
    manifest, raw = frozen_release()
    first = create_review_attestation(
        manifest=manifest, artifact_bytes=raw, reviewer_id="reviewer-a",
        reviewer_affiliation="institution-a", reviewer_role="reviewer",
        reviewed_utc=NOW, conflict_status="unknown", scope_results=SCOPES,
    )
    second = create_review_attestation(
        manifest=manifest, artifact_bytes=raw, reviewer_id="reviewer-b",
        reviewer_affiliation="institution-b", reviewer_role="reviewer",
        reviewed_utc=NOW, conflict_status="none_declared",
        scope_results={**SCOPES, "split_and_leakage_review": "fail"},
    )
    result = evaluate_review_set(
        manifest=manifest, artifact_bytes=raw, attestations=[first, second]
    )
    assert result["declared_review_complete"] is False
    assert result["conflict_free_status_verified"] is False


def test_reproduction_receipt_binds_release_evaluation_and_environment():
    manifest, raw = frozen_release()
    report = {"manifest_sha256": manifest["manifest_sha256"], "evaluation_sha256": "a" * 64}
    receipt = create_reproduction_receipt(
        manifest=manifest, artifact_bytes=raw, evaluation_report=report,
        reproducer_id="reproducer-a", reproducer_affiliation="lab-a",
        executed_utc=NOW, command="python -m imia.evaluate",
        outcome="exact_reproduction", reproduced_evaluation_sha256="a" * 64,
    )
    verified = verify_reproduction_receipt(
        receipt, manifest_sha256=manifest["manifest_sha256"], evaluation_sha256="a" * 64
    )
    assert verified["valid"] is True
    assert verified["execution_authenticated"] is False


def test_exact_reproduction_requires_matching_digest():
    manifest, raw = frozen_release()
    report = {"manifest_sha256": manifest["manifest_sha256"], "evaluation_sha256": "a" * 64}
    with pytest.raises(BenchmarkReviewError, match="matching evaluation digest"):
        create_reproduction_receipt(
            manifest=manifest, artifact_bytes=raw, evaluation_report=report,
            reproducer_id="reproducer-a", reproducer_affiliation="lab-a",
            executed_utc=NOW, command="python -m imia.evaluate",
            outcome="exact_reproduction", reproduced_evaluation_sha256="b" * 64,
        )


def test_discrepancy_requires_a_summary():
    manifest, raw = frozen_release()
    report = {"manifest_sha256": manifest["manifest_sha256"], "evaluation_sha256": "a" * 64}
    with pytest.raises(BenchmarkReviewError, match="requires a summary"):
        create_reproduction_receipt(
            manifest=manifest, artifact_bytes=raw, evaluation_report=report,
            reproducer_id="reproducer-a", reproducer_affiliation="lab-a",
            executed_utc=NOW, command="python -m imia.evaluate",
            outcome="discrepancy", reproduced_evaluation_sha256="b" * 64,
        )


def test_tampered_release_is_rejected_before_review():
    manifest, raw = frozen_release()
    raw["artifact-test_data"] = b"tampered"
    with pytest.raises(BenchmarkReviewError, match="verification failed"):
        attestation(manifest, raw, "reviewer-a", "institution-a")
