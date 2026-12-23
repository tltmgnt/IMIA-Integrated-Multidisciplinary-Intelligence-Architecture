from m53_proof_kernel import verify, imp


def test_premise_and_mp():
    steps = [
        {"rule": "premise", "index": 0, "formula": "P"},
        {"rule": "premise", "index": 1, "formula": imp("P", "Q")},
        {"rule": "mp", "antecedent": 0, "implication": 1, "formula": "Q"},
    ]
    assert verify(["P", imp("P", "Q")], "Q", steps).status == "CHECKED"
    assert verify(["P"], "Q", steps).status == "REJECTED"


def test_axioms():
    k = imp("P", imp("Q", "P"))
    s = imp(imp("P", imp("Q", "R")), imp(imp("P", "Q"), imp("P", "R")))
    for rule, f in [("K", k), ("S", s)]:
        assert verify([], f, [{"rule": rule, "formula": f}]).status == "CHECKED"
        assert verify([], "P", [{"rule": rule, "formula": "P"}]).status == "REJECTED"


def test_invalid_and_incomplete():
    assert verify([], "P", []).status == "INCOMPLETE"
    assert verify(["P"], "Q", [{"rule": "premise", "index": 0, "formula": "P"}]).status == "INCOMPLETE"
    assert verify([], "P", [{"rule": "mp", "antecedent": 0, "implication": 0, "formula": "P"}]).status == "REJECTED"
    assert verify([], "P", [{"rule": "oracle", "formula": "P"}]).status == "REJECTED"
    assert verify(["P"], "P", [{"rule": "premise", "index": -1, "formula": "P"}]).status == "REJECTED"
    assert verify([], "P", [{"rule": "K", "formula": ["bad", "P", "P"]}]).status == "REJECTED"


def test_scope_and_tampering():
    steps = [{"rule": "premise", "index": 0, "formula": "P"}]
    assert verify(["P"], "P", steps).status == "CHECKED"
    assert verify(["Q"], "P", steps).status == "REJECTED"
    assert verify(["P"], "Q", steps).status == "INCOMPLETE"
    assert verify([], "P", [{"rule": "K", "formula": imp("P", imp("Q", "Q"))}]).status == "REJECTED"
