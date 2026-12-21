import pytest
from imia.tect_controller import Controller


def test_lifecycle_and_replay(tmp_path):
    c = Controller()
    c.propose("c1", "A testable claim", "agent")
    c.transition("c1", "under_review", "reviewer", "Inspect evidence")
    c.transition("c1", "supported", "reviewer", "Evidence assessed", ["e1"])
    c.transition("c1", "reproduced", "replicator", "Independent repeat", ["e2"], "run-1")
    path = tmp_path / "memory.json"
    c.save(path)
    restored = Controller.load(path)
    assert restored.history() == c.history()
    assert restored.claim("c1") == c.claim("c1")
    assert restored.claim("c1")["status"] == "reproduced"


def test_invalid_transitions_do_not_change_history():
    c = Controller()
    c.propose("c", "Claim", "agent")
    with pytest.raises(ValueError):
        c.transition("c", "supported", "reviewer", "skip", ["e"])
    c.transition("c", "under_review", "reviewer", "review")
    with pytest.raises(ValueError):
        c.transition("c", "supported", "reviewer", "missing evidence")
    assert len(c.history()) == 2
    assert c.claim("c")["status"] == "under_review"


def test_reproduction_requires_record():
    c = Controller()
    c.propose("c", "Claim", "agent")
    c.transition("c", "under_review", "r", "review")
    c.transition("c", "supported", "r", "assessment", ["e"])
    with pytest.raises(ValueError):
        c.transition("c", "reproduced", "r", "repeat", ["e2"])


def test_rejection_and_reopening():
    c = Controller()
    c.propose("c", "Claim", "agent")
    c.transition("c", "under_review", "r", "review")
    c.transition("c", "rejected", "r", "counterexample")
    c.transition("c", "under_review", "r", "new evidence")
    assert c.claim("c")["status"] == "under_review"
    with pytest.raises(ValueError):
        c.propose("c", "Duplicate", "agent")
