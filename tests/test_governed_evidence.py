import pytest
from imia.evidence import EvidenceRecord
from imia.evidence_assessment import Assessment
from imia.governed_evidence import record_assessment
from imia.tect_controller import Controller


def setup():
    c = Controller()
    c.propose("c1", "claim", "author")
    c.transition("c1", "under_review", "reviewer", "start")
    e = EvidenceRecord("e1", "s1", "local:1", "measurement",
                       "2026-01-01T00:00:00Z", "manual")
    a = Assessment("c1", "e1", "reviewer", "supports", "reason")
    return c, e, a


def test_explicit_support():
    c, e, a = setup()
    result = record_assessment(c, "c1", "author", [e], [a],
                               "supported", "reviewer", "reviewed")
    assert result.status == "supported"
    assert c.claim("c1")["status"] == "supported"


def test_no_support_without_evidence():
    c, e, a = setup()
    with pytest.raises(ValueError):
        record_assessment(c, "c1", "author", [e], [], "supported",
                          "reviewer", "reviewed")
    assert c.claim("c1")["status"] == "under_review"


def test_author_cannot_review():
    c, e, a = setup()
    with pytest.raises(ValueError):
        record_assessment(c, "c1", "author", [e], [a], "supported",
                          "author", "reviewed")


def test_inconclusive_and_no_reproduction():
    c, e, a = setup()
    record_assessment(c, "c1", "author", [e], [], "inconclusive",
                      "reviewer", "missing review")
    assert c.claim("c1")["status"] == "inconclusive"
    with pytest.raises(ValueError):
        record_assessment(c, "c1", "author", [e], [a], "reproduced",
                          "reviewer", "not a reproduction")


def test_wrong_claim_and_state():
    c, e, a = setup()
    with pytest.raises(ValueError):
        record_assessment(c, "c1", "author", [e],
                          [Assessment("other", "e1", "reviewer", "supports", "reason")],
                          "supported", "reviewer", "reviewed")
    with pytest.raises(ValueError):
        record_assessment(c, "c1", "author", [e], [a], "reproduced",
                          "reviewer", "reviewed")
