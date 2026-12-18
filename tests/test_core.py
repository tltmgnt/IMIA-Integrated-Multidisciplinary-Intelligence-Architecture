import pytest
from imia.contracts import ScientificSystem, Edge
from imia.engine import run_analysis
from imia.examples import biology_pair
from imia.verification import ClaimRecord

def test_demo_finds_expected_gaps():
    observed, target = biology_pair()
    report = run_analysis(observed, target)
    assert report["gap_analysis"]["topology"]["missing_nodes"] == ["metabolite_C"]
    assert len(report["gap_analysis"]["topology"]["missing_edges"]) == 1
    assert all(h["status"] == "proposed" for h in report["hypotheses"])

def test_dangling_edge_is_invalid():
    system = ScientificSystem("x", "x", "physics", edges=[Edge("a", "b", "couples")])
    assert system.validate()

def test_digest_is_deterministic():
    a, _ = biology_pair()
    assert a.content_digest() == a.content_digest()

def test_claim_needs_evidence_to_be_supported():
    claim = ClaimRecord("C-1", "Example claim")
    with pytest.raises(ValueError):
        claim.transition("supported")
    claim.transition("supported", evidence_refs=["source:example"], reviewer="reviewer")
    assert claim.status == "supported"
