import pytest
from imia.proof_obligations import Obligation, State, validate_registry, from_review_tasks

H = "a" * 64


def test_review_tasks_are_not_verified():
    items = from_review_tasks([{"problem_id": "p", "source_sha256": H}])
    assert items[0].state == State.REVIEW_REQUIRED
    assert not items[0].evidence


def test_reject_unreviewed_verification():
    with pytest.raises(ValueError, match="independent review"):
        validate_registry([Obligation("a", "p", "statement", H, state=State.VERIFIED)])


def test_reject_cycle_and_missing_dependency():
    a = Obligation("a", "p", "statement", H, ("b",))
    b = Obligation("b", "p", "statement", H, ("a",))
    with pytest.raises(ValueError, match="cycle"):
        validate_registry([a, b])
    with pytest.raises(ValueError, match="unknown dependency"):
        validate_registry([a])


def test_reject_duplicate_and_invalid_digest():
    a = Obligation("a", "p", "statement", H)
    with pytest.raises(ValueError, match="duplicate"):
        validate_registry([a, a])
    with pytest.raises(ValueError, match="digest"):
        validate_registry([Obligation("b", "p", "statement", "bad")])
