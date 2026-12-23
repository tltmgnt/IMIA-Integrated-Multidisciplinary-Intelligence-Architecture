import pytest
from imia import proof_dependency_analysis as m


def test_order():
    g = m.analyze_dependencies(root="r", dependencies={"r":["a"], "a":["b"], "b":[], "unused":[]})
    assert g["order"] == ["b","a","r"]
    assert g["unreachable"] == ["unused"]
    assert not g["actual_lean_dependencies_verified"]


@pytest.mark.parametrize("deps", [{"r":["r"]}, {"r":["x"]}, {"r":["a","a"],"a":[]}])
def test_invalid(deps):
    with pytest.raises(ValueError):
        m.analyze_dependencies(root="r", dependencies=deps)


def test_baseline_block(monkeypatch):
    monkeypatch.setattr(m, "reproduce", lambda **kw: {"gate":"BLOCKED"})
    out = m.run_removal_experiments(root="r", dependencies={"r":["a"],"a":[]},
                                    baseline={}, variants={"a":{}})
    assert out["experiments"][0]["status"] == "BASELINE_BLOCKED"


def test_variant_outcomes(monkeypatch):
    monkeypatch.setattr(m, "reproduce", lambda **kw: {"gate":kw["gate"]})
    out = m.run_removal_experiments(root="r", dependencies={"r":["a","b"],"a":[],"b":[]},
        baseline={"gate":"REVIEW_REQUIRED"}, variants={"a":{"gate":"REVIEW_REQUIRED"},"b":{"gate":"BLOCKED"}})
    assert [x["status"] for x in out["experiments"]] == ["VARIANT_ACCEPTED_REVIEW_REQUIRED","VARIANT_BLOCKED"]
    assert not out["logical_necessity_proven"]
    assert not out["claim_promoted"]


def test_budget():
    with pytest.raises(ValueError, match="budget"):
        m.run_removal_experiments(root="r", dependencies={"r":["a","b"],"a":[],"b":[]},
            baseline={}, variants={"a":{},"b":{}}, max_experiments=1)
