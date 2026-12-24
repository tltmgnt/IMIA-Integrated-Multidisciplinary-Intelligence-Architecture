from imia.domain_model import validate_independent_verification
from imia.independent_verifier import (
    adversarial_record_mutations,
    execute_reference_verification,
    sha256_json,
)


def _verify(reference_output=None, attested=True):
    expected = {"score": 7, "witness": [1, 0, 1]}
    actual_reference = expected if reference_output is None else reference_output
    return execute_reference_verification(
        problem_id="p-vs-np",
        frozen_input={"formula": "x1 and not x2", "seed": 19},
        candidate_output=expected,
        reference_runner=lambda frozen: actual_reference,
        candidate_implementation_id="candidate:solver-a@abc123",
        verifier_implementation_id="reference:enumerator-b@def456",
        separate_authoring_attested=attested,
    )


def test_reference_verification_matches_and_does_not_promote_claim():
    result = _verify()
    assert result["validation"]["valid"]
    assert result["assurance_class"] == "BOUNDED_OUTPUT_MATCH"
    assert result["record"]["outcome"] == "MATCH"
    assert result["theorem_verified"] is False
    assert result["claim_promotion"] is False


def test_reference_verification_detects_output_mismatch():
    result = _verify({"score": 8, "witness": [1, 1, 1]})
    assert result["validation"]["valid"]
    assert result["record"]["outcome"] == "MISMATCH"
    assert result["assurance_class"] == "BOUNDED_OUTPUT_MISMATCH"
    assert result["theorem_verified"] is False


def test_unattested_reference_is_rejected():
    result = _verify(attested=False)
    assert not result["validation"]["valid"]
    assert result["assurance_class"] == "NOT_INDEPENDENT"


def test_reference_runner_must_be_callable():
    try:
        execute_reference_verification(
            problem_id="p-vs-np", frozen_input={}, candidate_output={},
            reference_runner=None, candidate_implementation_id="a",
            verifier_implementation_id="b", separate_authoring_attested=True,
        )
    except TypeError as exc:
        assert "callable" in str(exc)
    else:
        raise AssertionError("non-callable reference runner was accepted")


def test_canonical_json_digest_is_order_independent():
    assert sha256_json({"b": 2, "a": 1}) == sha256_json({"a": 1, "b": 2})


def test_adversarial_mutations_are_all_rejected():
    record = _verify()["record"]
    mutations = adversarial_record_mutations(record)
    assert len(mutations) == 7
    for name, mutated in mutations.items():
        result = validate_independent_verification(mutated)
        assert not result["valid"], f"mutation unexpectedly accepted: {name}"


def test_matching_outputs_require_identical_digest():
    record = _verify()["record"]
    record["candidate_output_sha256"] = "0" * 64
    result = validate_independent_verification(record)
    assert not result["valid"]
    assert any("identical" in error for error in result["errors"])
