import copy
import pytest

from imia.theory_validation import validate_theory_validation_dossier


def digest(char):
    return char * 64


def dossier():
    artifact = digest("a")
    return {
        "claim_id": "CLAIM-1",
        "artifact_sha256": artifact,
        "proof_obligations": [
            {"id": "O-1", "statement": "The objective is bounded.",
             "source_sha256": digest("b")},
            {"id": "O-2", "statement": "The assignment satisfies capacity.",
             "source_sha256": digest("c")},
        ],
        "formal_checks": [
            {"obligation_id": oid, "backend": "lean", "proof_sha256": digest(ch),
             "environment_sha256": digest("d"), "exit_code": 0, "reported_result": "PASS"}
            for oid, ch in [("O-1", "e"), ("O-2", "f")]
        ],
        "replications": [
            {"independent_operator_id": "reviewer-A", "run_id": "run-A",
             "artifact_sha256": artifact, "result_sha256": digest("9"),
             "environment_sha256": digest("1"), "reported_outcome": "REPRODUCED"},
            {"independent_operator_id": "reviewer-B", "run_id": "run-B",
             "artifact_sha256": artifact, "result_sha256": digest("9"),
             "environment_sha256": digest("2"), "reported_outcome": "REPRODUCED"},
        ],
    }


def test_complete_dossier_is_only_ready_for_governance_review():
    result = validate_theory_validation_dossier(dossier())
    assert result["status"] == "READY_FOR_INDEPENDENT_GOVERNANCE_REVIEW"
    assert result["formal_verification"]["status"] == "PASS_REPORTED"
    assert result["independent_reproduction"]["status"] == "MATCH_REPORTED"
    assert result["governance"]["scientific_acceptance"] == "NOT_EVALUATED"
    assert result["governance"]["tect_transition_authorized"] is False


def test_missing_formal_check_blocks_readiness():
    data = dossier()
    data["formal_checks"].pop()
    result = validate_theory_validation_dossier(data)
    assert result["status"] == "INCOMPLETE_OR_INVALID"
    assert any("missing obligations" in e for e in result["errors"])


def test_nonzero_exit_code_does_not_count_as_pass():
    data = dossier()
    data["formal_checks"][0]["exit_code"] = 1
    result = validate_theory_validation_dossier(data)
    assert result["status"] == "INCOMPLETE_OR_INVALID"
    assert result["formal_verification"]["status"] == "NOT_ESTABLISHED"


def test_reused_operator_is_not_independent():
    data = dossier()
    data["replications"][1]["independent_operator_id"] = "reviewer-A"
    result = validate_theory_validation_dossier(data)
    assert result["status"] == "INCOMPLETE_OR_INVALID"
    assert any("operator is not independent" in e for e in result["errors"])


def test_conflicting_replication_results_are_not_a_match():
    data = dossier()
    data["replications"][1]["result_sha256"] = digest("8")
    result = validate_theory_validation_dossier(data)
    assert result["status"] == "INCONCLUSIVE"
    assert result["independent_reproduction"]["consistent_result_digest"] is False


def test_artifact_mismatch_is_rejected():
    data = dossier()
    data["replications"][0]["artifact_sha256"] = digest("7")
    result = validate_theory_validation_dossier(data)
    assert result["status"] == "INCOMPLETE_OR_INVALID"


def test_requires_two_independent_reproductions_minimum():
    with pytest.raises(ValueError):
        validate_theory_validation_dossier(dossier(), min_independent_reproductions=1)


def test_malformed_dossier_rejected():
    with pytest.raises(ValueError):
        validate_theory_validation_dossier("not an object")
