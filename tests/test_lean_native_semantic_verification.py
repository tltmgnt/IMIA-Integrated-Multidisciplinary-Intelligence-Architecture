import hashlib
from dataclasses import replace
import pytest

from imia.lean_native_semantic_verification import (
    LeanSemanticPolicy, LeanNativeInspection, seal_lean_native_inspection,
    assess_lean_native_inspection, run_lean_native_inspection,
    validate_semantic_assessment,
)

def sha(value): return hashlib.sha256(value.encode()).hexdigest()

def policy(**changes):
    base = dict(
        problem_id="riemann-hypothesis", statement_id="rh-main", statement_version=2,
        statement_sha256=sha("registered statement"), declaration_name="rh_main",
        expected_declaration_type="RiemannHypothesis",
        allowed_axioms=("propext", "Classical.choice", "Quot.sound"),
        required_imports=("Mathlib.NumberTheory.LSeries",),
        forbidden_imports=("Unsafe",), expected_source_sha256=sha("source"),
        expected_project_manifest_sha256=sha("project"),
        expected_kernel_binary_sha256=sha("kernel"), expected_lean_version="4.37.1",
        expected_kernel_version="Lean.Kernel.v4.37.1")
    base.update(changes)
    return LeanSemanticPolicy(**base)

def report(p=None, **changes):
    p = p or policy()
    fields = dict(
        inspection_id="inspect-1", problem_id=p.problem_id, statement_id=p.statement_id,
        statement_version=p.statement_version, statement_sha256=p.statement_sha256,
        source_sha256=p.expected_source_sha256, declaration_name=p.declaration_name,
        declaration_type=p.expected_declaration_type,
        axiom_dependencies=("propext", "Classical.choice", "Quot.sound"),
        transitive_imports=("Mathlib.NumberTheory.LSeries",),
        unresolved_dependencies=(), lean_version=p.expected_lean_version,
        kernel_version=p.expected_kernel_version,
        kernel_binary_sha256=p.expected_kernel_binary_sha256,
        project_manifest_sha256=p.expected_project_manifest_sha256,
        environment_sha256=sha("environment"), runner_id="lean-runner-1",
        runner_attestation_sha256=sha("attestation"), exit_code=0)
    fields.update(changes)
    return seal_lean_native_inspection(**fields)

def test_exact_semantic_and_dependency_report_is_reviewable():
    p=policy()
    result=assess_lean_native_inspection(p, report(p))
    assert result.status == "LEAN_SEMANTIC_REPORT_CONFORMANT_REQUIRES_EXTERNAL_REVIEW"
    validate_semantic_assessment(result)

def test_statement_version_mismatch_blocks():
    p=policy()
    r=report(p, statement_version=3)
    assert "STATEMENT_BINDING_MISMATCH" in assess_lean_native_inspection(p,r).blockers

def test_statement_digest_mismatch_blocks():
    p=policy()
    r=report(p, statement_sha256=sha("other"))
    assert "STATEMENT_BINDING_MISMATCH" in assess_lean_native_inspection(p,r).blockers

def test_declaration_type_mismatch_blocks():
    p=policy()
    r=report(p, declaration_type="True")
    assert "DECLARATION_TYPE_MISMATCH" in assess_lean_native_inspection(p,r).blockers

def test_declaration_name_mismatch_blocks():
    p=policy()
    r=report(p, declaration_name="different")
    assert "DECLARATION_NAME_MISMATCH" in assess_lean_native_inspection(p,r).blockers

def test_unapproved_axiom_blocks():
    p=policy()
    r=report(p, axiom_dependencies=("propext","sorryAx"))
    assert "UNAPPROVED_AXIOM_DEPENDENCY" in assess_lean_native_inspection(p,r).blockers

def test_missing_required_transitive_import_blocks():
    p=policy()
    r=report(p, transitive_imports=())
    assert "REQUIRED_IMPORT_MISSING" in assess_lean_native_inspection(p,r).blockers

def test_forbidden_import_blocks():
    p=policy()
    r=report(p, transitive_imports=("Mathlib.NumberTheory.LSeries","Unsafe"))
    assert "FORBIDDEN_IMPORT_PRESENT" in assess_lean_native_inspection(p,r).blockers

def test_unresolved_transitive_dependency_blocks():
    p=policy()
    r=report(p, unresolved_dependencies=("Missing.Module",))
    assert "UNRESOLVED_TRANSITIVE_DEPENDENCY" in assess_lean_native_inspection(p,r).blockers

def test_source_substitution_blocks():
    p=policy()
    r=report(p, source_sha256=sha("substituted"))
    assert "SOURCE_DIGEST_MISMATCH" in assess_lean_native_inspection(p,r).blockers

def test_project_manifest_mismatch_blocks():
    p=policy()
    r=report(p, project_manifest_sha256=sha("different project"))
    assert "PROJECT_MANIFEST_MISMATCH" in assess_lean_native_inspection(p,r).blockers

def test_kernel_binary_mismatch_blocks():
    p=policy()
    r=report(p, kernel_binary_sha256=sha("different kernel"))
    assert "KERNEL_BINARY_MISMATCH" in assess_lean_native_inspection(p,r).blockers

def test_lean_version_mismatch_blocks():
    p=policy()
    r=report(p, lean_version="4.36.0")
    assert "LEAN_VERSION_MISMATCH" in assess_lean_native_inspection(p,r).blockers

def test_kernel_version_mismatch_blocks():
    p=policy()
    r=report(p, kernel_version="other")
    assert "KERNEL_VERSION_MISMATCH" in assess_lean_native_inspection(p,r).blockers

def test_failed_inspection_blocks():
    p=policy()
    r=report(p, exit_code=1)
    assert "LEAN_INSPECTION_FAILED" in assess_lean_native_inspection(p,r).blockers

def test_injected_adapter_is_called_and_validated():
    p=policy()
    result=run_lean_native_inspection(p, lambda supplied: report(supplied))
    assert result.status == "LEAN_SEMANTIC_REPORT_CONFORMANT_REQUIRES_EXTERNAL_REVIEW"

def test_tampered_report_digest_is_rejected():
    p=policy()
    r=replace(report(p), declaration_type="False")
    with pytest.raises(ValueError, match="digest"):
        assess_lean_native_inspection(p,r)

def test_semantic_assessment_cannot_promote_theorem_state():
    p=policy()
    result=assess_lean_native_inspection(p,report(p))
    forged=replace(result, proof_validity="PROVED")
    with pytest.raises(ValueError, match="promote"):
        validate_semantic_assessment(forged)
