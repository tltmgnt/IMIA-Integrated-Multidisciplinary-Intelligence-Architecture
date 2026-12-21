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
