import subprocess
from unittest.mock import patch

import pytest

from imia.formal_kernel import verify_lean_artifact
from imia.proof_registry import Assumption, Claim, ProofRegistry
from imia.theorem_assurance import (
    audit_lean_axioms, classify_axiom_policy, register_axiom_audit,
    register_statement_traceability_review, verify_traceability_record_integrity,
)


def _which(command):
    return "/usr/bin/lean" if command == "lean" else None


def _lean_run(args, **kwargs):
    if args[-1] == "--version":
        return subprocess.CompletedProcess(args, 0, "Lean (version 4.37.1)", "")
    return subprocess.CompletedProcess(
        args, 0, "theorem demo depends on axioms: [propext, Classical.choice]\n", ""
    )


def _sample_registry(tmp_path):
    proof = tmp_path / "Demo.lean"
    proof.write_text("theorem demo : True := by trivial\n")
    registry = ProofRegistry(
        claims=[Claim("claim-1", "The intended proposition", "PROPOSED")],
        assumptions=[Assumption("assumption-1", "Declared condition")],
    )
    with patch("imia.formal_kernel.shutil.which", side_effect=_which), patch(
        "imia.formal_kernel.subprocess.run", side_effect=_lean_run
    ):
        record = verify_lean_artifact(
            proof, theorem_name="demo", claim_id="claim-1",
            registry=registry, evidence_id="formal-1",
        )
    registry = ProofRegistry.from_dict(record["updated_registry"])
    return proof, registry, record


def test_axiom_audit_uses_lean_print_axioms_and_fingerprints_source(tmp_path):
    proof = tmp_path / "Demo.lean"
    proof.write_text("theorem demo : True := by trivial\n")
    with patch("imia.theorem_assurance.shutil.which", side_effect=_which), patch(
        "imia.theorem_assurance.subprocess.run", side_effect=_lean_run
    ):
        result = audit_lean_axioms(proof, theorem_name="demo")
    assert result["status"] == "AXIOM_AUDIT_COMPLETE"
    assert result["axioms"] == ["Classical.choice", "propext"]
    assert result["source_sha256"]


def test_axiom_audit_fails_closed_when_toolchain_missing(tmp_path):
    proof = tmp_path / "Demo.lean"
    proof.write_text("theorem demo : True := by trivial\n")
    with patch("imia.theorem_assurance.shutil.which", return_value=None):
        result = audit_lean_axioms(proof, theorem_name="demo")
    assert result["status"] == "AXIOM_AUDIT_NOT_RUN"
    assert result["axiom_set_complete"] is False


def test_axiom_policy_flags_unreviewed_axioms():
    audit = {
        "status": "AXIOM_AUDIT_COMPLETE", "axiom_set_complete": True,
        "axioms": ["propext", "Classical.choice"], "audit_sha256": "b" * 64,
    }
    policy = classify_axiom_policy(audit, reviewed_allowlist=["propext"])
    assert policy["status"] == "UNREVIEWED_AXIOMS_PRESENT"
    assert policy["unreviewed_axioms"] == ["Classical.choice"]


def test_axiom_policy_does_not_treat_incomplete_audit_as_clean():
    audit = {"status": "AXIOM_AUDIT_UNPARSED", "axiom_set_complete": False, "axioms": []}
    assert classify_axiom_policy(audit)["status"] == "AXIOM_SET_UNKNOWN"


def test_traceability_requires_passed_check_and_human_match_attestation(tmp_path):
    _, registry, record = _sample_registry(tmp_path)
    with pytest.raises(ValueError, match="statement_match"):
        register_statement_traceability_review(
            registry, review_id="review-1", claim_id="claim-1",
            formal_check_id="formal-1", decision="APPROVED",
            statement_match=False, reviewer="independent-reviewer",
            review_record_id="review-record-1", mapping_rationale="Not equivalent.",
            assumption_ids=["assumption-1"],
            expected_artifact_sha256=record["proof_artifact"]["sha256"],
        )


def test_approved_traceability_review_is_recorded_without_claim_promotion(tmp_path):
    _, registry, record = _sample_registry(tmp_path)
    updated = register_statement_traceability_review(
        registry, review_id="review-1", claim_id="claim-1",
        formal_check_id="formal-1", decision="APPROVED",
        statement_match=True, reviewer="independent-reviewer",
        review_record_id="review-record-1",
        mapping_rationale="Reviewer confirms the formal proposition matches the scoped claim.",
        assumption_ids=["assumption-1"],
        expected_artifact_sha256=record["proof_artifact"]["sha256"],
    )
    assert updated.claims[0].status == "PROPOSED"
    assert updated.traceability_reviews[0].decision == "APPROVED"
    assert verify_traceability_record_integrity(updated, review_id="review-1")["valid"]


def test_traceability_rejects_failed_formal_check_and_hash_mismatch(tmp_path):
    _, registry, record = _sample_registry(tmp_path)
    formal = registry.formal_checks[0]
    from dataclasses import replace
    failed = ProofRegistry(
        claims=registry.claims, assumptions=registry.assumptions,
        formal_checks=[replace(formal, formal_check_status="FORMAL_CHECK_FAILED")],
    )
    with pytest.raises(ValueError, match="FORMAL_CHECK_PASSED"):
        register_statement_traceability_review(
            failed, review_id="review-fail", claim_id="claim-1",
            formal_check_id="formal-1", decision="APPROVED",
            statement_match=True, reviewer="reviewer",
            review_record_id="record", mapping_rationale="Reviewed.",
            expected_artifact_sha256=record["proof_artifact"]["sha256"],
        )
    with pytest.raises(ValueError, match="hash"):
        register_statement_traceability_review(
            registry, review_id="review-hash", claim_id="claim-1",
            formal_check_id="formal-1", decision="NEEDS_REVIEW",
            statement_match=False, reviewer="reviewer",
            review_record_id="record", mapping_rationale="Reviewed.",
            expected_artifact_sha256="0" * 64,
        )


def test_unknown_assumptions_and_duplicate_review_ids_rejected(tmp_path):
    _, registry, record = _sample_registry(tmp_path)
    kwargs = dict(
        review_id="review-1", claim_id="claim-1", formal_check_id="formal-1",
        decision="NEEDS_REVIEW", statement_match=False, reviewer="reviewer",
        review_record_id="record", mapping_rationale="Needs review.",
        expected_artifact_sha256=record["proof_artifact"]["sha256"],
    )
    with pytest.raises(ValueError, match="unknown assumption"):
        register_statement_traceability_review(
            registry, **kwargs, assumption_ids=["missing"]
        )
    updated = register_statement_traceability_review(registry, **kwargs)
    with pytest.raises(ValueError, match="duplicate"):
        register_statement_traceability_review(updated, **kwargs)


def test_rejects_invalid_lean_theorem_identifier(tmp_path):
    proof = tmp_path / "Demo.lean"
    proof.write_text("theorem demo : True := by trivial\n")
    with pytest.raises(ValueError, match="qualified Lean identifier"):
        audit_lean_axioms(proof, theorem_name="demo; #eval IO.println 1")



def test_axiom_audit_persists_in_proof_registry_and_round_trips(tmp_path):
    _, registry, record = _sample_registry(tmp_path)
    audit = {
        "status": "AXIOM_AUDIT_COMPLETE",
        "source_sha256": record["proof_artifact"]["sha256"],
        "audit_sha256": "c" * 64,
        "axioms": ["propext"],
        "axiom_set_complete": True,
    }
    policy = classify_axiom_policy(audit, reviewed_allowlist=["propext"])
    updated = register_axiom_audit(
        registry, audit_id="axiom-audit-1", formal_check_id="formal-1",
        audit=audit, policy=policy,
    )
    assert updated.axiom_audits[0].status == "AXIOM_AUDIT_COMPLETE"
    assert updated.axiom_audits[0].policy_status == "AXIOMS_WITHIN_REVIEWED_ALLOWLIST"
    assert updated.validate() == []
    restored = ProofRegistry.from_dict(updated.to_dict())
    assert restored.to_dict() == updated.to_dict()


def test_axiom_audit_attachment_rejects_wrong_source_hash(tmp_path):
    _, registry, _ = _sample_registry(tmp_path)
    audit = {
        "status": "AXIOM_AUDIT_COMPLETE", "source_sha256": "d" * 64,
        "audit_sha256": "c" * 64, "axioms": [], "axiom_set_complete": True,
    }
    with pytest.raises(ValueError, match="source hash"):
        register_axiom_audit(
            registry, audit_id="wrong-source", formal_check_id="formal-1",
            audit=audit,
        )
