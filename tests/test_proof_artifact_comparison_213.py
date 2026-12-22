from dataclasses import replace
import hashlib

import pytest

from imia.proof_artifact_comparison_213 import (
    ProofArtifactBundle, compare_proof_artifacts, compare_portfolio_artifacts,
    validate_comparison,
)


def h(value):
    return hashlib.sha256(value.encode()).hexdigest()


def bundle(bundle_id="a", candidate="cand-a", overrides=None, **kwargs):
    artifacts = {
        "statement": h("statement-v1"),
        "formal_statement": h("theorem Foo : P"),
        "source": h("theorem Foo : P := by sorry"),
        "project_manifest": h("project"),
        "toolchain_manifest": h("lean-toolchain"),
        "environment_manifest": h("environment"),
        "kernel_result": h("kernel-output"),
        "proof_trace": h("proof-trace"),
        "dependency_manifest": h("deps"),
    }
    artifacts.update(overrides or {})
    return ProofArtifactBundle(
        bundle_id=bundle_id, problem_id="riemann_hypothesis", candidate_id=candidate,
        statement_version=1, artifact_digests=tuple(sorted(artifacts.items())),
        execution_receipt_sha256=h("execution-receipt"),
        runner_attestation_receipt_sha256=h("runner-attestation"),
        **kwargs,
    )


def test_identical_artifacts_report_byte_identity_not_semantic_equivalence():
    left = bundle()
    right = bundle(bundle_id="b", candidate="cand-b")
    report = compare_proof_artifacts(left, right)
    assert report.statement_byte_identical
    assert report.formal_statement_byte_identical
    assert report.kernel_result_byte_identical
    assert report.semantic_equivalence == "NOT_ASSESSED"
    assert report.proof_validity == "NOT_VERIFIED"
    assert report.theorem_resolution == "NOT_ASSESSED"
    assert report.claim_state_mutated is False


def test_source_difference_is_reported_without_claiming_inequivalence():
    left = bundle()
    right = bundle(bundle_id="b", overrides={"source": h("different source")})
    report = compare_proof_artifacts(left, right)
    assert "source" in report.differing_fields
    assert report.semantic_equivalence == "NOT_ASSESSED"
    assert report.decision == "ARTIFACTS_DIFFER_OR_INCOMPLETE"


def test_statement_mismatch_is_blocker():
    report = compare_proof_artifacts(
        bundle(), bundle(bundle_id="b", overrides={"statement": h("other statement")}))
    assert "STATEMENT_ARTIFACT_MISMATCH" in report.blockers


def test_formal_statement_mismatch_is_blocker():
    report = compare_proof_artifacts(
        bundle(), bundle(bundle_id="b", overrides={"formal_statement": h("theorem Bar : Q")}))
    assert "FORMAL_STATEMENT_ARTIFACT_MISMATCH" in report.blockers


def test_kernel_result_mismatch_is_reported():
    report = compare_proof_artifacts(
        bundle(), bundle(bundle_id="b", overrides={"kernel_result": h("different kernel output")}))
    assert "kernel_result" in report.differing_fields
    assert not report.kernel_result_byte_identical


def test_toolchain_and_environment_mismatch_are_reported():
    report = compare_proof_artifacts(bundle(), bundle(bundle_id="b", overrides={
        "toolchain_manifest": h("other toolchain"),
        "environment_manifest": h("other environment"),
    }))
    assert {"toolchain_manifest", "environment_manifest"}.issubset(report.differing_fields)


def test_execution_receipt_mismatch_blocks_exact_receipt_identity():
    report = compare_proof_artifacts(
        bundle(), bundle(bundle_id="b", execution_receipt_sha256=h("other receipt")))
    assert "EXECUTION_RECEIPTS_DIFFER" in report.blockers
    assert not report.execution_receipts_identical


def test_runner_attestation_mismatch_is_reported():
    report = compare_proof_artifacts(
        bundle(), bundle(bundle_id="b", runner_attestation_receipt_sha256=h("other attestation")))
    assert "RUNNER_ATTESTATIONS_DIFFER" in report.blockers


def test_missing_required_artifact_is_rejected():
    row = bundle()
    incomplete = replace(row, artifact_digests=tuple(
        (k, v) for k, v in row.artifact_digests if k != "kernel_result"))
    with pytest.raises(ValueError, match="required artifact"):
        incomplete.validate()


def test_duplicate_artifact_field_rejected():
    row = bundle()
    with pytest.raises(ValueError, match="duplicate"):
        replace(row, artifact_digests=row.artifact_digests + (row.artifact_digests[0],)).validate()


def test_invalid_digest_rejected():
    row = bundle()
    broken = replace(row, artifact_digests=tuple(
        (k, "bad" if k == "source" else v) for k, v in row.artifact_digests))
    with pytest.raises(ValueError, match="source"):
        broken.validate()


def test_problem_mismatch_is_blocker():
    report = compare_proof_artifacts(
        bundle(), bundle(bundle_id="b", problem_id="p_vs_np"))
    assert "PROBLEM_ID_MISMATCH" in report.blockers


def test_statement_version_mismatch_is_blocker():
    report = compare_proof_artifacts(bundle(), bundle(bundle_id="b", statement_version=2))
    assert "STATEMENT_VERSION_MISMATCH" in report.blockers


def test_attestation_absence_is_explicit_unknown():
    report = compare_proof_artifacts(
        bundle(runner_attestation_receipt_sha256=None),
        bundle(bundle_id="b", runner_attestation_receipt_sha256=None))
    assert report.runner_attestations_identical is None


def test_receipt_tampering_detected():
    report = compare_proof_artifacts(bundle(), bundle(bundle_id="b"))
    with pytest.raises(ValueError, match="digest mismatch"):
        validate_comparison(replace(report, decision="FORGED"))


def test_semantic_equivalence_promotion_rejected():
    report = compare_proof_artifacts(bundle(), bundle(bundle_id="b"))
    with pytest.raises(ValueError, match="semantic equivalence"):
        validate_comparison(replace(report, semantic_equivalence="EQUIVALENT"))


def test_portfolio_compares_only_supplied_pairs():
    result = compare_portfolio_artifacts({
        "riemann_hypothesis": (bundle(), bundle(bundle_id="b"))
    })
    assert tuple(result) == ("riemann_hypothesis",)
    assert result["riemann_hypothesis"].semantic_equivalence == "NOT_ASSESSED"


def test_portfolio_key_problem_mismatch_rejected():
    with pytest.raises(ValueError, match="does not match"):
        compare_portfolio_artifacts({
            "p_vs_np": (bundle(), bundle(bundle_id="b"))
        })


def test_invalid_pair_rejected():
    with pytest.raises(ValueError, match="pair"):
        compare_portfolio_artifacts({"riemann_hypothesis": (bundle(),)})


def test_proof_state_never_promoted():
    report = compare_proof_artifacts(bundle(), bundle(bundle_id="b"))
    assert report.proof_validity == "NOT_VERIFIED"
    assert report.theorem_resolution == "NOT_ASSESSED"
    assert report.claim_state_mutated is False
