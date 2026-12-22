import hashlib
import json
import pytest

from imia.artifact_backed_proof_verification import (
    ProofArtifactSpec, ReplayArtifactManifest, inspect_lean_source,
    validate_dependency_closure, verify_replay_artifact,
    validate_artifact_assessment,
)

def sha(data): return hashlib.sha256(data).hexdigest()

def make_spec(source, **changes):
    statement = "theorem target : True"
    values = dict(
        artifact_id="a1", problem_id="riemann-hypothesis", statement_id="s1",
        statement_version=1, statement_text=statement,
        statement_sha256=sha(statement.encode()), source_path="Main.lean",
        source_sha256=sha(source), declaration_name="target",
        expected_imports=("Mathlib",), expected_axioms=(),
        registered_assumptions=(), dependency_artifact_ids=(),
        reviewed_proposition_sha256=sha(statement.encode()),
        reviewer_id="reviewer-1", review_attestation="review-record-1",
    )
    values.update(changes)
    return ProofArtifactSpec(**values)

def test_source_bytes_are_hashed_and_inventoried():
    src=b"import Mathlib\ntheorem target : True := by trivial\n"
    report=inspect_lean_source(make_spec(src),src)
    assert report.actual_source_sha256 == sha(src)
    assert report.status == "STATIC_INVENTORY_CONFORMANT"
    assert report.inventory.declaration_names == ("target",)
    validate_artifact_assessment(report)

def test_source_substitution_is_blocked():
    src=b"import Mathlib\ntheorem target : True := by trivial\n"
    report=inspect_lean_source(make_spec(src),src+b"-- changed")
    assert "SOURCE_DIGEST_MISMATCH" in report.blockers

def test_missing_declaration_is_blocked():
    src=b"import Mathlib\ntheorem other : True := by trivial\n"
    assert "DECLARATION_NOT_FOUND" in inspect_lean_source(make_spec(src),src).blockers

def test_unexpected_import_is_reported():
    src=b"import Mathlib\nimport Unsafe.Module\ntheorem target : True := by trivial\n"
    assert "Unsafe.Module" in inspect_lean_source(make_spec(src),src).unexpected_imports

def test_missing_expected_import_is_reported():
    src=b"theorem target : True := by trivial\n"
    assert "Mathlib" in inspect_lean_source(make_spec(src),src).missing_imports

def test_declared_axiom_inventory_is_checked():
    src=b"import Mathlib\naxiom customAxiom : True\ntheorem target : True := by trivial\n"
    spec=make_spec(src, expected_axioms=("customAxiom",))
    assert inspect_lean_source(spec,src).status == "STATIC_INVENTORY_CONFORMANT"

def test_unexpected_axiom_is_blocked():
    src=b"import Mathlib\naxiom customAxiom : True\ntheorem target : True := by trivial\n"
    assert "UNDECLARED_AXIOMS_PRESENT" in inspect_lean_source(make_spec(src),src).blockers

def test_placeholder_proof_token_is_blocked():
    src=b"import Mathlib\ntheorem target : True := by sorry\n"
    assert "PLACEHOLDER_PROOF_TOKEN_PRESENT" in inspect_lean_source(make_spec(src),src).blockers

def test_comment_mentions_do_not_count_as_placeholder():
    src=b"import Mathlib\n-- sorry is discussed here\ntheorem target : True := by trivial\n"
    assert not inspect_lean_source(make_spec(src),src).blockers

def test_dependency_order_is_topological():
    a=b"import Mathlib\ntheorem target : True := by trivial\n"
    root=make_spec(a, artifact_id="root", dependency_artifact_ids=("base",))
    base=make_spec(a, artifact_id="base")
    order=validate_dependency_closure((root,base))
    assert order.index("base") < order.index("root")

def test_missing_dependency_is_rejected():
    src=b"import Mathlib\ntheorem target : True := by trivial\n"
    with pytest.raises(ValueError, match="missing artifact dependencies"):
        validate_dependency_closure((make_spec(src, dependency_artifact_ids=("absent",)),))

def test_dependency_cycle_is_rejected():
    src=b"import Mathlib\ntheorem target : True := by trivial\n"
    a=make_spec(src, artifact_id="a", dependency_artifact_ids=("b",))
    b=make_spec(src, artifact_id="b", dependency_artifact_ids=("a",))
    with pytest.raises(ValueError, match="cycle"):
        validate_dependency_closure((a,b))

def test_duplicate_artifact_ids_are_rejected():
    src=b"import Mathlib\ntheorem target : True := by trivial\n"
    with pytest.raises(ValueError, match="duplicate"):
        validate_dependency_closure((make_spec(src),make_spec(src)))

def test_replay_manifest_is_bound_to_actual_bytes():
    src=b"import Mathlib\ntheorem target : True := by trivial\n"
    spec=make_spec(src)
    manifest=ReplayArtifactManifest(
        "r1","a1",spec.problem_id,spec.statement_id,1,sha(src),spec.statement_sha256,
        "Lean 4.x","kernel-x",sha(b"kernel"),sha(b"project"),sha(b"execution"),"KERNEL_ACCEPTED")
    raw=json.dumps(manifest.__dict__,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
    result=verify_replay_artifact(raw,spec=spec,source_bytes=src,
        trusted_execution_result_sha256=sha(b"execution"),
        expected_kernel_binary_sha256=sha(b"kernel"),
        expected_project_manifest_sha256=sha(b"project"))
    assert result.status == "REPLAY_ARTIFACT_BOUND_REQUIRES_EXTERNAL_PROOF_REVIEW"

def test_replay_source_substitution_is_blocked():
    src=b"import Mathlib\ntheorem target : True := by trivial\n"
    spec=make_spec(src)
    manifest=ReplayArtifactManifest(
        "r1","a1",spec.problem_id,spec.statement_id,1,sha(src),spec.statement_sha256,
        "Lean 4.x","kernel-x",sha(b"kernel"),sha(b"project"),sha(b"execution"),"KERNEL_ACCEPTED")
    raw=json.dumps(manifest.__dict__,sort_keys=True,separators=(",",":")).encode()
    result=verify_replay_artifact(raw,spec=spec,source_bytes=src+b"-- swapped",
        trusted_execution_result_sha256=sha(b"execution"),
        expected_kernel_binary_sha256=sha(b"kernel"),
        expected_project_manifest_sha256=sha(b"project"))
    assert "REPLAY_BINDING_MISMATCH:source_sha256" in result.blockers

def test_replay_rejected_outcome_cannot_pass():
    src=b"import Mathlib\ntheorem target : True := by trivial\n"
    spec=make_spec(src)
    manifest=ReplayArtifactManifest(
        "r1","a1",spec.problem_id,spec.statement_id,1,sha(src),spec.statement_sha256,
        "Lean 4.x","kernel-x",sha(b"kernel"),sha(b"project"),sha(b"execution"),"KERNEL_REJECTED")
    raw=json.dumps(manifest.__dict__,sort_keys=True,separators=(",",":")).encode()
    result=verify_replay_artifact(raw,spec=spec,source_bytes=src,
        trusted_execution_result_sha256=sha(b"execution"),
        expected_kernel_binary_sha256=sha(b"kernel"),
        expected_project_manifest_sha256=sha(b"project"))
    assert result.status == "REPLAY_ARTIFACT_BLOCKED"

def test_tampered_artifact_assessment_digest_is_rejected():
    from dataclasses import replace
    src=b"import Mathlib\ntheorem target : True := by trivial\n"
    report=inspect_lean_source(make_spec(src),src)
    with pytest.raises(ValueError, match="digest"):
        validate_artifact_assessment(replace(report, status="FORGED"))
