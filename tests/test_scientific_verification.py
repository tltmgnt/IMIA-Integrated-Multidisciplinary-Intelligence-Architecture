import pytest
from imia.scientific_verification import check_equality, evaluate_cases


@pytest.mark.parametrize("left,right,verdict", [
    ("1/2", "2/4", "supported"),
    ("-1", "1", "contradicted"),
    ("1/0", "1", "inconclusive"),
    ("1+2", "3", "inconclusive"),
    ("0", "0", "supported"),
])
def test_exact_checks(left, right, verdict):
    assert check_equality("c", left, right).verdict == verdict


def test_reference_scoring():
    cases = [{"claim_id": "c", "left": "1", "right": "2", "expected": "contradicted"}]
    assert evaluate_cases(cases)["accuracy"] == 1
    assert evaluate_cases([])["accuracy"] is None
    with pytest.raises(ValueError):
        evaluate_cases(cases + cases)
    with pytest.raises(ValueError):
        check_equality("", "1", "1")
