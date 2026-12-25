import copy

import pytest

from imia.formal_proof_attestation import (
    validate_formal_proof_attestation,
    verify_formal_proof_validation_fingerprint,
)

COMMIT = "a" * 40
STATEMENT = "b" * 64
DIGEST = "c" * 64


def attestation(**overrides):
    value = {
        "schema": "imia.formal-proof-attestation.v1",
        "assistant": "lean",
        "theorem": "Example.add_comm",
        "toolchain_version": "Lean 4.12.0",
        "build_command": "lake build",
        "workflow": "formal-proof-ci.yml",
        "run_id": "github-actions:123456",
        "source_commit": COMMIT,
        "statement_sha256": STATEMENT,
        "proof_artifact_sha256": DIGEST,
        "dependency_lock_sha256": "d" * 64,
        "assumptions": ["Classical.choice"],
        "checks": {"build": "passed", "kernel": "passed"},
    }
    value.update(overrides)
    return value


def validate(value=None, **kwargs):
    return validate_formal_proof_attestation(
        value or attestation(),
        expected_commit=kwargs.get("commit", COMMIT),
        expected_statement_sha256=kwargs.get("statement", STATEMENT),
    )


def test_matching_lean_attestation_passes_metadata_gates():
    result = validate()
    assert result["status"] == "FORMAL_ARTIFACT_VALIDATED"
    assert result["blockers"] == []
    assert result["limits"]["attestation_authenticity_verified"] is False
    assert result["limits"]["global_theorem_truth_established"] is False
    assert verify_formal_proof_validation_fingerprint(result)


def test_coq_is_supported_as_a_metadata_format():
    result = validate(attestation(assistant="coq", theorem="Example.add_comm"))
    assert result["assistant"] == "coq"
    assert result["status"] == "FORMAL_ARTIFACT_VALIDATED"


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"source_commit": "e" * 40}, "SOURCE_COMMIT_MISMATCH"),
        ({"statement_sha256": "f" * 64}, "THEOREM_STATEMENT_MISMATCH"),
        ({"checks": {"build": "failed", "kernel": "passed"}},
         "PROOF_BUILD_NOT_PASSED"),
        ({"checks": {"build": "passed", "kernel": "not_run"}},
         "KERNEL_CHECK_NOT_PASSED"),
    ],
)
def test_mismatched_or_failed_gates_block(overrides, expected):
    result = validate(attestation(**overrides))
    assert result["status"] == "BLOCKED"
    assert expected in result["blockers"]


def test_expected_statement_digest_is_required_to_match():
    result = validate(statement="e" * 64)
    assert result["status"] == "BLOCKED"
    assert "THEOREM_STATEMENT_MISMATCH" in result["blockers"]


def test_invalid_digest_is_rejected():
    with pytest.raises(ValueError, match="SHA-256"):
        validate(attestation(proof_artifact_sha256="not-a-digest"))


def test_invalid_assistant_is_rejected():
    with pytest.raises(ValueError, match="lean or coq"):
        validate(attestation(assistant="sage"))


def test_assumptions_must_be_explicit_strings():
    with pytest.raises(ValueError, match="assumptions"):
        validate(attestation(assumptions=["", 3]))


def test_fingerprint_detects_record_mutation():
    result = validate()
    changed = copy.deepcopy(result)
    changed["assumptions"].append("Undeclared.extra")
    assert not verify_formal_proof_validation_fingerprint(changed)


def test_untrusted_attestation_is_never_claimed_authenticated():
    result = validate()
    assert result["limits"] == {
        "attestation_authenticity_verified": False,
        "proof_assistant_execution_performed": False,
        "human_mathematical_review_performed": False,
        "global_theorem_truth_established": False,
    }
