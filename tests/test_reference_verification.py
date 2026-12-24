import pytest

from imia.reference_verification import (
    compare_reference_implementations,
    create_frozen_case,
    validate_frozen_case,
)


def _case():
    return create_frozen_case(
        case_id="zeta-truncation-height-10-v1",
        problem_id="riemann-hypothesis",
        contract_version="imia.domain-model/1.0",
        inputs={"height": 10, "terms": 100, "precision": "1/1000"},
    )


def _compare(candidate, reference, **overrides):
    metadata = {
        "candidate_implementation_id": "candidate-python-v1",
        "reference_implementation_id": "reference-rust-v1",
        "candidate_author_identity": "candidate-team",
        "reference_author_identity": "reference-team",
        "candidate_source_sha256": "a" * 64,
        "reference_source_sha256": "b" * 64,
    }
    metadata.update(overrides)
    return compare_reference_implementations(
        _case(),
        candidate_runner=candidate,
        reference_runner=reference,
        **metadata,
    )


def test_frozen_case_digest_is_stable_and_valid():
    case = _case()
    assert validate_frozen_case(case) == []
    assert case["inputs_sha256"] == _case()["inputs_sha256"]


def test_frozen_case_tampering_is_detected():
    case = _case()
    case["inputs"]["height"] = 20
    assert "frozen input digest mismatch" in validate_frozen_case(case)


def test_identical_outputs_produce_bounded_match():
    result = _compare(lambda x: {"sum": x["height"] + x["terms"]},
                      lambda x: {"sum": x["terms"] + x["height"]})
    assert result["valid"]
    assert result["outcome"] == "MATCH"
    assert result["claim_promotion"] is False
    assert result["requires_external_independence_review"] is True


def test_different_outputs_produce_mismatch():
    result = _compare(lambda x: {"value": 1}, lambda x: {"value": 2})
    assert result["valid"]
    assert result["outcome"] == "MISMATCH"
    assert result["candidate_output_sha256"] != result["reference_output_sha256"]


def test_each_runner_receives_an_isolated_copy():
    seen = []

    def candidate(inputs):
        inputs["height"] = -1
        seen.append(inputs["height"])
        return {"ok": True}

    def reference(inputs):
        seen.append(inputs["height"])
        return {"ok": True}

    case = _case()
    result = compare_reference_implementations(
        case,
        candidate_runner=candidate,
        reference_runner=reference,
        candidate_implementation_id="candidate",
        reference_implementation_id="reference",
        candidate_author_identity="author-a",
        reference_author_identity="author-b",
        candidate_source_sha256="a" * 64,
        reference_source_sha256="b" * 64,
    )
    assert result["outcome"] == "MATCH"
    assert seen == [-1, 10]
    assert case["inputs"]["height"] == 10


def test_runner_exception_is_inconclusive_not_a_match():
    def fail(_):
        raise RuntimeError("simulated failure")

    result = _compare(fail, lambda x: x)
    assert result["valid"]
    assert result["outcome"] == "INCONCLUSIVE"
    assert result["error_type"] == "RuntimeError"


@pytest.mark.parametrize(
    "override",
    [
        {"candidate_implementation_id": "same", "reference_implementation_id": "same"},
        {"candidate_author_identity": "same", "reference_author_identity": "same"},
        {"candidate_source_sha256": "c" * 64, "reference_source_sha256": "c" * 64},
        {"reference_source_sha256": "not-a-digest"},
    ],
)
def test_non_distinct_or_invalid_implementation_metadata_is_rejected(override):
    result = _compare(lambda x: x, lambda x: x, **override)
    assert not result["valid"]
    assert result["outcome"] == "INCONCLUSIVE"
    assert result["claim_promotion"] is False


def test_non_json_output_is_inconclusive():
    result = _compare(lambda x: object(), lambda x: x)
    assert result["outcome"] == "INCONCLUSIVE"
    assert result["error_type"] == "TypeError"
