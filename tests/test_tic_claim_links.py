from dataclasses import replace
import pytest

from imia.proof_registry import Claim, ProofRegistry
from imia.tic_finding import TICFinding, canonical_finding_digest
from imia.tic_claim_links import TICClaimLinkRegistry


def finding():
    payload = {"gaps": [{"id": "gap-1"}]}
    return TICFinding(
        finding_id="finding-1", created_at="2026-12-23T12:00:00Z",
        observed_structure_ref="obs-structure", target_structure_ref="target-structure",
        dataset_ref="dataset-1", dataset_sha256="a" * 64,
        observation_refs=("obs-1",),
        filtration={"metric": "euclidean", "construction": "vietoris-rips", "max_dimension": 2},
        backend={"name": "reference", "version": "1.0"},
        result={"payload": payload, "output_sha256": canonical_finding_digest(payload)},
        uncertainty={"status": "UNKNOWN", "details": None},
        evidence_refs=("dataset-1", "obs-1", "source-1"),
        interpretation_status="CONTRADICTED_BY_EVIDENCE",
    )


def registry():
    return ProofRegistry(claims=[
        Claim("hyp-1", "Candidate hypothesis", "PROPOSED", ("dataset-1", "obs-1", "source-1")),
        Claim("claim-1", "Established research claim", "SUPPORTED", ("dataset-1", "obs-1", "source-1")),
    ])


def test_proposal_links_finding_to_hypothesis_without_promoting_claim():
    proofs = registry()
    before = proofs.to_dict()
    links = TICClaimLinkRegistry()
    link = links.propose(finding(), proofs, link_id="link-1", claim_id="hyp-1",
                         relation="CONTRADICTS", rationale="Observed counterexample candidate")
    assert link.review_state == "PENDING_REVIEW"
    assert proofs.to_dict() == before


def test_review_is_append_only_and_does_not_change_claim_status():
    proofs = registry()
    before = proofs.to_dict()
    links = TICClaimLinkRegistry()
    original = links.propose(finding(), proofs, link_id="link-1", claim_id="claim-1",
                             relation="QUALIFIES", rationale="Scope limitation")
    reviewed = links.review("link-1", decision="ACCEPTED", reviewer="reviewer-A",
                            review_record_id="review-001")
    assert reviewed.review_state == "ACCEPTED"
    assert links.links == [original]
    assert links.links[0].review_state == "PENDING_REVIEW"
    assert links.current_link("link-1") == reviewed
    assert len(links.review_events) == 1
    assert proofs.to_dict() == before


def test_support_and_contradiction_links_can_coexist():
    links = TICClaimLinkRegistry()
    proofs = registry()
    links.propose(finding(), proofs, link_id="support-1", claim_id="claim-1",
                  relation="SUPPORTS", rationale="One evidence interpretation")
    links.propose(finding(), proofs, link_id="contra-1", claim_id="claim-1",
                  relation="CONTRADICTS", rationale="Competing interpretation")
    assert {item.relation for item in links.links} == {"SUPPORTS", "CONTRADICTS"}


def test_unknown_claim_and_invalid_evidence_are_rejected():
    links = TICClaimLinkRegistry()
    with pytest.raises(ValueError, match="not registered"):
        links.propose(finding(), registry(), link_id="x", claim_id="absent",
                      relation="SUPPORTS", rationale="test")
    with pytest.raises(ValueError, match="must be unique references"):
        links.propose(finding(), registry(), link_id="y", claim_id="claim-1",
                      relation="SUPPORTS", rationale="test", evidence_ids=("other",))
    with pytest.raises(ValueError, match="sequence"):
        links.propose(finding(), registry(), link_id="z", claim_id="claim-1",
                      relation="SUPPORTS", rationale="test", evidence_ids="obs-1")


def test_stale_finding_digest_is_detected():
    links = TICClaimLinkRegistry()
    f = finding()
    links.propose(f, registry(), link_id="link-1", claim_id="claim-1",
                  relation="SUPPORTS", rationale="test")
    changed = replace(f, provenance={"revision": "changed"})
    assert any("finding digest changed" in error for error in links.validate({"finding-1": changed}, registry()))


def test_link_round_trip_preserves_proposal_and_review_history():
    links = TICClaimLinkRegistry()
    links.propose(finding(), registry(), link_id="link-1", claim_id="claim-1",
                  relation="ADDRESSES", rationale="Addresses a structural gap")
    links.review("link-1", decision="NEEDS_MORE_EVIDENCE", reviewer="reviewer-A",
                 review_record_id="review-002")
    restored = TICClaimLinkRegistry.from_dict(links.to_dict())
    assert restored.to_dict() == links.to_dict()
    assert restored.current_link("link-1").review_state == "NEEDS_MORE_EVIDENCE"
    assert restored.validate({"finding-1": finding()}, registry()) == []


def test_legacy_reviewed_link_payload_migrates_to_event():
    legacy = {
        "schema": "imia.tic-claim-links.v1",
        "links": [{
            "link_id": "link-1", "finding_id": "finding-1", "finding_digest": "a" * 64,
            "claim_id": "claim-1", "relation": "SUPPORTS", "rationale": "legacy",
            "evidence_ids": ["obs-1"], "review_state": "ACCEPTED",
            "reviewer": "reviewer-A", "review_record_id": "review-001",
        }],
    }
    restored = TICClaimLinkRegistry.from_dict(legacy)
    assert restored.links[0].review_state == "PENDING_REVIEW"
    assert restored.current_link("link-1").review_state == "ACCEPTED"
    assert len(restored.review_events) == 1


def test_duplicate_and_repeat_review_are_rejected():
    links = TICClaimLinkRegistry()
    links.propose(finding(), registry(), link_id="link-1", claim_id="claim-1",
                  relation="SUPPORTS", rationale="test")
    links.review("link-1", decision="ACCEPTED", reviewer="reviewer-A",
                 review_record_id="review-001")
    with pytest.raises(ValueError, match="already been reviewed"):
        links.review("link-1", decision="REJECTED", reviewer="reviewer-B",
                     review_record_id="review-002")
    with pytest.raises(ValueError, match="duplicate TIC claim link"):
        links.propose(finding(), registry(), link_id="link-1", claim_id="claim-1",
                      relation="SUPPORTS", rationale="again")


def test_malformed_serialization_fails_closed():
    with pytest.raises(ValueError, match="must be lists"):
        TICClaimLinkRegistry.from_dict({"schema": "imia.tic-claim-links.v1", "links": {}})
    with pytest.raises(ValueError, match="invalid TIC claim-link record"):
        TICClaimLinkRegistry.from_dict({
            "schema": "imia.tic-claim-links.v1",
            "links": [{"link_id": "x", "unexpected": True}],
        })
