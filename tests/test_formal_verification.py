import hashlib
import json

import pytest

from imia.formal_verification import create_formal_check_record


def test_successful_compilation_is_not_claim_acceptance(tmp_path):
    proof = tmp_path / "Basic.lean"
    proof.write_text("theorem demo : 1 + 1 = 2 := by norm_num\n")
    record = create_formal_check_record(
        proof,
        theorem_name="demo",
        theorem_statement="1 + 1 = 2",
        lean_version="leanprover/lean4:v4.37.1",
        mathlib_revision="v4.37.1",
        imports=("Mathlib", "Mathlib"),
        axioms=(),
        compiler_result="success",
        repository_commit="abc123",
    )

    assert record["execution"]["formal_check_status"] == "FORMAL_CHECK_PASSED"
    assert record["proof_artifact"]["sha256"] == hashlib.sha256(
        proof.read_bytes()
    ).hexdigest()
    assert record["toolchain"]["imports"] == ["Mathlib"]
    assert record["assurance_boundary"]["mathematical_claim_accepted"] is False
    assert record["assurance_boundary"]["tect_x_automatic_promotion"] is False
    json.dumps(record)


@pytest.mark.parametrize(
    ("compiler_result", "expected"),
    [
        ("failure", "FORMAL_CHECK_FAILED"),
        ("not_run", "FORMAL_CHECK_NOT_RUN"),
    ],
)
def test_non_success_results_are_preserved(tmp_path, compiler_result, expected):
    proof = tmp_path / "Candidate.lean"
    proof.write_text("-- candidate only\n")
    record = create_formal_check_record(
        proof,
        theorem_name="candidate",
        theorem_statement="A proposed statement",
        lean_version="leanprover/lean4:v4.37.1",
        mathlib_revision="v4.37.1",
        imports=(),
        axioms=("propext",),
        compiler_result=compiler_result,
    )
    assert record["execution"]["formal_check_status"] == expected


def test_missing_artifact_is_rejected(tmp_path):
    with pytest.raises(FileNotFoundError):
        create_formal_check_record(
            tmp_path / "missing.lean",
            theorem_name="demo",
            theorem_statement="True",
            lean_version="Lean 4",
            mathlib_revision="Mathlib",
            imports=(),
            axioms=(),
            compiler_result="not_run",
        )


def test_missing_theorem_metadata_is_rejected(tmp_path):
    proof = tmp_path / "Basic.lean"
    proof.write_text("theorem demo : True := by trivial\n")
    with pytest.raises(ValueError, match="theorem_name"):
        create_formal_check_record(
            proof,
            theorem_name=" ",
            theorem_statement="True",
            lean_version="Lean 4",
            mathlib_revision="Mathlib",
            imports=(),
            axioms=(),
            compiler_result="success",
        )


def test_invalid_compiler_result_is_rejected(tmp_path):
    proof = tmp_path / "Basic.lean"
    proof.write_text("theorem demo : True := by trivial\n")
    with pytest.raises(ValueError, match="compiler_result"):
        create_formal_check_record(
            proof,
            theorem_name="demo",
            theorem_statement="True",
            lean_version="Lean 4",
            mathlib_revision="Mathlib",
            imports=(),
            axioms=(),
            compiler_result="passed",
        )


from imia.formal_verification import register_formal_check
from imia.proof_registry import Claim, Dependency, ProofRegistry


def sample_formal_registry():
    return ProofRegistry(
        claims=[
            Claim("lemma", "Base lemma", "SUPPORTED", ("prior-evidence",)),
            Claim("theorem", "Dependent theorem", "REPRODUCED"),
            Claim("unrelated", "Independent result", "SUPPORTED"),
        ],
        dependencies=[Dependency("lemma", "theorem")],
    )


def sample_formal_record(status="FORMAL_CHECK_PASSED"):
    return {
        "theorem_name": "IMIA.nat_add_zero",
        "proof_artifact": {"sha256": "a" * 64},
        "execution": {"formal_check_status": status},
    }


def test_formal_check_attaches_to_claim_without_promoting_or_accepting():
    registry = sample_formal_registry()
    updated = register_formal_check(
        registry, "lemma", sample_formal_record(), evidence_id="lean-check-001"
    )
    lemma = next(item for item in updated.claims if item.id == "lemma")
    assert lemma.status == "SUPPORTED"
    assert lemma.evidence_ids == ("prior-evidence", "lean-check-001")
    assert "formal-check:lean-check-001" in lemma.provenance
    assert len(updated.formal_checks) == 1
    assert updated.formal_checks[0].formal_check_status == "FORMAL_CHECK_PASSED"
    assert registry.formal_checks == []


def test_failed_and_not_run_formal_checks_are_retained_as_evidence():
    for status in ("FORMAL_CHECK_FAILED", "FORMAL_CHECK_NOT_RUN"):
        updated = register_formal_check(
            sample_formal_registry(),
            "lemma",
            sample_formal_record(status),
            evidence_id=f"check-{status.lower()}",
        )
        assert updated.formal_checks[0].formal_check_status == status
        assert updated.validate() == []


def test_formal_check_registry_round_trip_and_dependency_invalidation():
    registry = register_formal_check(
        sample_formal_registry(),
        "lemma",
        sample_formal_record(),
        evidence_id="lean-check-002",
    )
    restored = ProofRegistry.from_dict(registry.to_dict())
    assert restored.to_dict() == registry.to_dict()
    revised = restored.invalidate_downstream("lemma")
    states = {item.id: item.status for item in revised.claims}
    assert states["theorem"] == "UNDER_REVIEW"
    assert states["unrelated"] == "SUPPORTED"
    assert revised.formal_checks == restored.formal_checks


def test_formal_check_rejects_unknown_claim_duplicate_id_and_bad_hash():
    registry = sample_formal_registry()
    with pytest.raises(KeyError, match="unknown claim"):
        register_formal_check(
            registry, "missing", sample_formal_record(), evidence_id="e1"
        )
    attached = register_formal_check(
        registry, "lemma", sample_formal_record(), evidence_id="e1"
    )
    with pytest.raises(ValueError, match="duplicate"):
        register_formal_check(
            attached, "lemma", sample_formal_record(), evidence_id="e1"
        )
    bad = sample_formal_record()
    bad["proof_artifact"]["sha256"] = "invalid"
    with pytest.raises(ValueError, match="SHA-256"):
        register_formal_check(
            registry, "lemma", bad, evidence_id="bad-hash"
        )
