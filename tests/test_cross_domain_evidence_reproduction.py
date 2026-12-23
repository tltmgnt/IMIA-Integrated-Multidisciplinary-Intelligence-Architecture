from imia.cross_domain_evidence import assess_mapping_evidence
from imia.cross_domain_evidence_review import assess_evidence_relevance
from imia.cross_domain_evidence_reproduction import (
    assess_review_reproduction, expected_review_set_digest,
)
from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.evidence import EvidenceRecord


def _review_assessment():
    registry = CampaignEvidenceRegistry()
    for evidence_id in ("ev-a", "ev-b"):
        registry.register_evidence(EvidenceRecord(
            evidence_id=evidence_id, source_id="synthetic:source",
            locator=f"fixture://{evidence_id}", evidence_type="synthetic_test_fixture",
            collected_at="2026-12-22T12:00:00+00:00", method="synthetic_fixture",
            description="Synthetic fixture only.", metadata={"synthetic": True},
        ))
    mapping = {
        "mapping_id": "map-replay-001", "source_domain": "algebra",
        "target_domain": "topology", "source_pattern_id": "p1", "target_pattern_id": "p2",
        "relation": "ANALOGY", "rationale": "Synthetic test mapping.",
        "assumptions": ["fixed definitions"], "preservation_obligations": ["identify invariant"],
        "evidence_refs": ["ev-a", "ev-b"], "proposer_id": "synthetic:proposer",
    }
    resolved = assess_mapping_evidence(mapping, registry)
    evidence = {item["evidence_id"]: item for item in resolved["resolved_evidence"]}
    reviews = []
    for evidence_id in ("ev-a", "ev-b"):
        reviews.append({
            "mapping_id": resolved["mapping"]["mapping_id"],
            "mapping_digest": resolved["mapping"]["mapping_digest"],
            "evidence_snapshot_digest": resolved["evidence_snapshot_digest"],
            "evidence_id": evidence_id, "evidence_digest": evidence[evidence_id]["record_digest"],
            "verdict": "RELEVANT", "reviewer_id": f"synthetic:reviewer-{evidence_id}",
            "reviewed_at": "2026-12-22T13:00:00+00:00",
            "rationale": "Synthetic relevance assertion only.",
        })
    return assess_evidence_relevance(resolved, reviews)


def _reproduction(assessment):
    digest = expected_review_set_digest(assessment)
    return {
        "reproduction_id": "synthetic-reproduction-001",
        "mapping_id": assessment["mapping_id"],
        "mapping_digest": assessment["mapping_digest"],
        "evidence_snapshot_digest": assessment["evidence_snapshot_digest"],
        "review_set_digest": digest,
        "replayed_review_set_digest": digest,
        "output_digest": digest,
        "operator_id": "synthetic:independent-operator",
        "implementation_id": "synthetic:independent-implementation",
        "environment_id": "synthetic:isolated-environment",
        "executed_at": "2026-12-22T14:00:00+00:00",
        "method": "independent canonical replay",
        "method_difference": "separately implemented replay procedure",
        "execution_attestation": "DECLARED_EXECUTED",
    }


def test_matching_replay_is_recorded_without_scientific_promotion():
    assessment = _review_assessment()
    result = assess_review_reproduction(assessment, _reproduction(assessment))
    assert result["status"] == "REPRODUCED_REVIEW_RECORD"
    assert result["review_replay_match"] is True
    assert result["independent_execution_verified"] is False
    assert result["evidence_support_established"] is False
    assert result["equivalence_established"] is False
    assert result["theorem_verified"] is False


def test_stale_mapping_digest_blocks_replay():
    assessment = _review_assessment()
    record = _reproduction(assessment)
    record["mapping_digest"] = "stale"
    result = assess_review_reproduction(assessment, record)
    assert result["status"] == "BLOCKED"
    assert any("mapping_digest" in error for error in result["errors"])


def test_replay_digest_mismatch_blocks():
    assessment = _review_assessment()
    record = _reproduction(assessment)
    record["replayed_review_set_digest"] = "0" * 64
    result = assess_review_reproduction(assessment, record)
    assert result["status"] == "BLOCKED"
    assert any("replayed_review_set_digest" in error for error in result["errors"])


def test_reproduction_operator_must_differ_from_all_reviewers():
    assessment = _review_assessment()
    record = _reproduction(assessment)
    record["operator_id"] = "synthetic:reviewer-ev-a"
    result = assess_review_reproduction(assessment, record)
    assert result["status"] == "BLOCKED"
    assert any("operator must differ" in error for error in result["errors"])


def test_invalid_execution_attestation_blocks_replay():
    assessment = _review_assessment()
    record = _reproduction(assessment)
    record["execution_attestation"] = "NOT_RUN"
    result = assess_review_reproduction(assessment, record)
    assert result["status"] == "BLOCKED"
    assert any("execution_attestation" in error for error in result["errors"])


def test_incomplete_m66_review_cannot_be_reproduced():
    assessment = _review_assessment()
    assessment["evidence_relevance_review_complete"] = False
    result = assess_review_reproduction(assessment, _reproduction(assessment))
    assert result["status"] == "BLOCKED"
