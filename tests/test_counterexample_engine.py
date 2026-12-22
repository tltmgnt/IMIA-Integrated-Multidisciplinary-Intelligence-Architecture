import copy
import pytest

from imia.counterexample_engine import search_counterexamples, verify_counterexample_result


def spec():
    return {
        "claim_id": "CLAIM-x-ge-2",
        "variables": {"x": {"min": 0, "max": 5}},
        "assumptions": [{"coefficients": {"x": 1}, "sense": ">=", "rhs": 0}],
        "claim": {"coefficients": {"x": 1}, "sense": ">=", "rhs": 2},
    }


def test_finds_concrete_counterexample():
    result = search_counterexamples(spec())
    assert result["status"] == "COUNTEREXAMPLE_FOUND"
    assert result["counterexample"]["assignment"] == {"x": 0}
    assert result["governance"]["claim_rejected_automatically"] is False


def test_no_counterexample_is_bounded_and_not_a_proof():
    data = spec()
    data["claim"]["rhs"] = 0
    result = search_counterexamples(data)
    assert result["status"] == "NO_COUNTEREXAMPLE_WITHIN_BOUNDS"
    assert result["search"]["complete"] is True
    assert result["governance"]["proof_of_unbounded_claim"] is False


def test_budget_exhaustion_is_not_reported_as_no_counterexample():
    data = spec()
    data["variables"]["x"]["max"] = 100
    result = search_counterexamples(data, max_states=3)
    assert result["status"] == "SEARCH_INCOMPLETE"
    assert result["search"]["complete"] is False


def test_assumptions_restrict_search_domain():
    data = spec()
    data["assumptions"] = [{"coefficients": {"x": 1}, "sense": ">=", "rhs": 2}]
    result = search_counterexamples(data)
    assert result["status"] == "NO_COUNTEREXAMPLE_WITHIN_BOUNDS"


def test_strict_inequality_counterexample():
    data = spec()
    data["claim"] = {"coefficients": {"x": 1}, "sense": "<", "rhs": 0}
    result = search_counterexamples(data)
    assert result["status"] == "COUNTEREXAMPLE_FOUND"


def test_rejects_unknown_variables_and_bad_coefficients():
    data = spec()
    data["claim"]["coefficients"] = {"missing": 1}
    with pytest.raises(ValueError):
        search_counterexamples(data)


def test_result_tampering_detected():
    result = search_counterexamples(spec())
    tampered = copy.deepcopy(result)
    tampered["counterexample"]["assignment"]["x"] = 4
    assert verify_counterexample_result(tampered)["valid"] is False


def test_malformed_budget_rejected():
    with pytest.raises(ValueError):
        search_counterexamples(spec(), max_states=0)
