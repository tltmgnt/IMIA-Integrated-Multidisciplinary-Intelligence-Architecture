from imia.cross_domain_evidence import assess_mapping_evidence
from imia.cross_domain_evidence_review import assess_evidence_relevance
from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.evidence import EvidenceRecord


def _assessment():
    registry = CampaignEvidenceRegistry()
    for evidence_id in ("ev-a", "ev-b"):
        registry.register_evidence(EvidenceRecord(
            evidence_id=evidence_id, source_id="synthetic:source",
            locator=f"fixture://{evidence_id}", evidence_type="synthetic_test_fixture",
            collected_at="2026-12-22T12:00:00+00:00", method="synthetic_fixture",
            description="Synthetic fixture only.", metadata={"synthetic": True},
        ))
    mapping = {
        "mapping_id": "map-review-001", "source_domain": "algebra",
        "target_domain": "topology", "source_pattern_id": "p1", "target_pattern_id": "p2",
        "relation": "ANALOGY", "rationale": "Synthetic test mapping.",
        "assumptions": ["fixed definitions"], "preservation_obligations": ["identify invariant"],
        "evidence_refs": ["ev-a", "ev-b"], "proposer_id": "synthetic:proposer",
    }
    return assess_mapping_evidence(mapping, registry)


def _reviews(assessment, verdicts=("RELEVANT", "RELEVANT")):
    resolved = {item["evidence_id"]: item for item in assessment["resolved_evidence"]}
    rows = []
    for evidence_id, verdict in zip(("ev-a", "ev-b"), verdicts):
        rows.append({
            "mapping_id": assessment["mapping"]["mapping_id"],
            "mapping_digest": assessment["mapping"]["mapping_digest"],
            "evidence_snapshot_digest": assessment["evidence_snapshot_digest"],
            "evidence_id": evidence_id,
            "evidence_digest": resolved[evidence_id]["record_digest"],
            "verdict": verdict, "reviewer_id": f"synthetic:reviewer-{evidence_id}",
            "reviewed_at": "2026-12-22T13:00:00+00:00",
            "rationale": "Synthetic reviewer rationale; not a scientific finding.",
        })
    return rows


def test_complete_relevance_review_remains_under_review_not_supported():
    assessment = _assessment()
    result = assess_evidence_relevance(assessment, _reviews(assessment))
    assert result["status"] == "UNDER_REVIEW"
    assert result["review_outcome"] == "ALL_REVIEWED_RELEVANT"
    assert result["evidence_relevance_review_complete"] is True
    assert result["evidence_support_established"] is False
    assert result["equivalence_established"] is False
    assert result["theorem_verified"] is False


def test_missing_review_blocks_completion():
    assessment = _assessment()
    result = assess_evidence_relevance(assessment, _reviews(assessment)[:1])
    assert result["status"] == "BLOCKED"
    assert "ev-b" in result["missing_evidence_ids"]


def test_stale_evidence_snapshot_binding_blocks_review():
    assessment = _assessment()
    reviews = _reviews(assessment)
    reviews[0]["evidence_snapshot_digest"] = "stale"
    result = assess_evidence_relevance(assessment, reviews)
    assert result["status"] == "BLOCKED"
    assert any("evidence_snapshot_digest" in error for error in result["errors"])


def test_duplicate_review_blocks_completion():
    assessment = _assessment()
    reviews = _reviews(assessment)
    reviews[1]["evidence_id"] = "ev-a"
    result = assess_evidence_relevance(assessment, reviews)
    assert result["status"] == "BLOCKED"
    assert any("duplicate review" in error for error in result["errors"])


def test_mixed_verdicts_are_recorded_without_promotion():
    assessment = _assessment()
    result = assess_evidence_relevance(
        assessment, _reviews(assessment, ("RELEVANT", "NOT_RELEVANT"))
    )
    assert result["status"] == "UNDER_REVIEW"
    assert result["review_outcome"] == "MIXED_REVIEW"
    assert result["evidence_support_established"] is False


def test_blocked_m65_assessment_cannot_be_reviewed():
    assessment = _assessment()
    assessment["status"] = "BLOCKED"
    result = assess_evidence_relevance(assessment, [])
    assert result["status"] == "BLOCKED"
    assert result["evidence_relevance_review_complete"] is False
