import itertools
import pytest
from imia_equivalence_m51 import transform, encode, decode, finite_check, satisfies, assurance

@pytest.mark.parametrize("cnf", [[], [[]], [[1]], [[1],[-1]], [[1,-1]], [[1,2],[-1,2]], [[1,1],[-1]], [[],[1]]])
def test_bridge(cnf):
    assert finite_check(cnf)["match"]
    variables = sorted({abs(x) for c in cnf for x in c})
    for vals in itertools.product((False, True), repeat=len(variables)):
        a = dict(zip(variables, vals))
        if satisfies(cnf, a):
            assert satisfies(cnf, decode(cnf, encode(cnf, a)))

def test_exhaustive_small():
    clauses = [[], [1], [-1], [2], [-2], [1,2], [1,-2], [-1,2], [-1,-2]]
    for n in range(4):
        for cs in itertools.product(clauses, repeat=n):
            assert finite_check(list(cs))["match"]

def test_reject_invalid():
    for cnf in [[[0]], [[True]], [["1"]]]:
        with pytest.raises(ValueError):
            transform(cnf)
    with pytest.raises(ValueError):
        decode([[1],[-1]], [0,1])

def test_gate_defaults():
    assert assurance()["status"] == "BLOCKED"
    assert assurance(specification=True, reduction_proof=True, formal_check=True)["status"] == "BLOCKED"
