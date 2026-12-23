import pytest
from m53_proof_kernel import imp
from m54_consensus import assess, semantic_check


def test_cross_checked():
    steps = [{"rule": "premise", "index": 0, "formula": "P"},
             {"rule": "premise", "index": 1, "formula": imp("P", "Q")},
             {"rule": "mp", "antecedent": 0, "implication": 1, "formula": "Q"}]
    r = assess(["P", imp("P", "Q")], "Q", steps)
    assert (r.status, r.syntactic, r.semantic) == ("CROSS_CHECKED", "CHECKED", "ENTAILED")


def test_counterexample():
    r = semantic_check(["P"], "Q")
    assert r.status == "COUNTEREXAMPLE"
    assert dict(r.counterexample) == {"P": True, "Q": False}
    assert assess(["P"], "Q", []).status == "NOT_ACCEPTED"


def test_entailment_is_not_certificate():
    assert semantic_check([], imp("P", "P")).status == "ENTAILED"
    assert assess([], imp("P", "P"), []).status == "NOT_ACCEPTED"


def test_budget():
    assert semantic_check(["P"], "Q", max_atoms=1).status == "INCONCLUSIVE"
    assert assess(["P"], "P", [{"rule": "premise", "index": 0, "formula": "P"}], 0).status == "INCONCLUSIVE"
    with pytest.raises(ValueError):
        semantic_check([], "P", max_atoms=-1)


def test_invalid_input():
    assert assess([], ["bad", "P", "Q"], []).status == "NOT_ACCEPTED"
    assert semantic_check(["P"], "P").assignments_checked == 2
