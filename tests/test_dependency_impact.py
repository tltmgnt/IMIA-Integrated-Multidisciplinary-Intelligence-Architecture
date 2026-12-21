import pytest
from imia.dependency_impact import DependencyGraph, reopen_dependents
from imia.tect_controller import Controller


def test_transitive_cycle_and_isolation():
    g = DependencyGraph(["e", "a", "b", "c", "other"],
                        [("e", "a"), ("a", "b"), ("b", "a"), ("b", "c")])
    assert g.impact(["e"]) == {"changed": ["e"], "affected": ["a", "b", "c"]}
    assert g.affected(["a", "b"]) == ["c"]
    assert g.affected([]) == []


def test_invalid_graph():
    with pytest.raises(ValueError):
        DependencyGraph(["a", "a"], [])
    with pytest.raises(ValueError):
        DependencyGraph(["a"], [("a", "b")])
    with pytest.raises(ValueError):
        DependencyGraph(["a"], []).affected(["b"])


def test_reopen_only_supported_dependents():
    c = Controller()
    for cid in ["c1", "c2", "c3"]:
        c.propose(cid, "claim", "author")
        c.transition(cid, "under_review", "reviewer", "review")
    c.transition("c1", "supported", "reviewer", "support", ["e1"])
    c.transition("c3", "supported", "reviewer", "support", ["e3"])
    g = DependencyGraph(["e", "a", "b", "other"], [("e", "a"), ("a", "b")])
    report = reopen_dependents(g, ["e"], c, {"a": "c1", "b": "c2", "other": "c3"}, "monitor")
    assert report["reopened_claims"] == ["c1"]
    assert c.claim("c1")["status"] == "under_review"
    assert c.claim("c2")["status"] == "under_review"
    assert c.claim("c3")["status"] == "supported"


def test_invalid_mapping_does_not_mutate():
    c = Controller()
    c.propose("c", "claim", "author")
    c.transition("c", "under_review", "reviewer", "review")
    c.transition("c", "supported", "reviewer", "support", ["e"])
    g = DependencyGraph(["e", "a", "b"], [("e", "a"), ("a", "b")])
    with pytest.raises(KeyError):
        reopen_dependents(g, ["e"], c, {"a": "c", "b": "missing"}, "monitor")
    assert c.claim("c")["status"] == "supported"
    with pytest.raises(ValueError):
        reopen_dependents(g, ["e"], c, {"a": "c", "b": "c"}, "monitor")
