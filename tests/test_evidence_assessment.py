import pytest
from imia.evidence import EvidenceRecord
from imia.evidence_assessment import Assessment, assess


def record():
    return EvidenceRecord("e1", "s1", "local:1", "measurement",
                          "2026-01-01T00:00:00Z", "manual")


def review(relation="supports", reviewer="reviewer"):
    return Assessment("c1", "e1", reviewer, relation, "reason")


def test_support_and_digest():
    result = assess("c1", "author", [record()], [review()])
    assert result.status == "supported"
    assert result.evidence_digests == (("e1", record().digest()),)


def test_conflict_and_missing():
    assert assess("c1", "author", [record()], []).status == "inconclusive"
    assert assess("c1", "author", [record()], [
        review(), review("contradicts", "other")]).status == "contested"


def test_independence_and_duplicates():
    with pytest.raises(ValueError):
        assess("c1", "author", [record()], [review(reviewer="author")])
    with pytest.raises(ValueError):
        assess("c1", "author", [record(), record()], [])
    with pytest.raises(ValueError):
        assess("c1", "author", [record()], [review(), review()])


def test_unknown_evidence():
    with pytest.raises(ValueError):
        assess("c1", "author", [], [review()])
