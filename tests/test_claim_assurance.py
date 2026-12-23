import pytest
from imia.evidence_registry import Registry, Experiment
from imia.claim_assurance import ClaimLedger


@pytest.fixture
def ledger(tmp_path):
    registry = Registry(str(tmp_path / "registry.sqlite"))
    registry.add(Experiment("a", "sum", "1", "[1,2]", "3", "sum"))
    registry.add(Experiment("b", "sum", "1", "[1,2]", "3", "sum", "a"))
    registry.add(Experiment("c", "sum", "1", "[1,2]", "4", "sum", "a"))
    yield ClaimLedger(registry)
    registry.close()


def test_review_and_revoke(ledger):
    ledger.review("claim", "sum", "reviewer", "matching results", "a", "b")
    assert ledger.history("claim")[-1].state == "REVIEWED_WITHIN_SCOPE"
    ledger.revoke("claim", "reviewer", "new concern")
    assert [e.state for e in ledger.history("claim")] == [
        "REVIEWED_WITHIN_SCOPE", "REVOKED"]
    with pytest.raises(ValueError):
        ledger.revoke("claim", "reviewer", "again")


def test_conflict_and_scope_rejected(ledger):
    with pytest.raises(ValueError):
        ledger.review("claim", "sum", "reviewer", "reason", "a", "c")
    with pytest.raises(ValueError):
        ledger.review("claim", "other", "reviewer", "reason", "a", "b")
    assert ledger.history("claim") == []


def test_missing_metadata(ledger):
    with pytest.raises(ValueError):
        ledger.review("claim", "sum", "", "reason", "a", "b")
    with pytest.raises(ValueError):
        ledger.revoke("claim", "reviewer", "reason")
