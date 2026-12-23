from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.cross_domain_evidence import assess_mapping_evidence
from imia.evidence import EvidenceRecord


def mapping(**changes):
    value = {
        "mapping_id": "map-evidence-001",
        "source_domain": "algebra",
        "target_domain": "topology",
        "source_pattern_id": "kernel-structure",
        "target_pattern_id": "invariant-structure",
        "relation": "STRUCTURAL_CORRESPONDENCE",
        "rationale": "Synthetic mapping used to test evidence resolution.",
        "assumptions": ["Definitions are fixed for this test."],
        "preservation_obligations": ["Identify the preserved operation."],
        "evidence_refs": ["ev-001"],
        "proposer_id": "synthetic:proposer",
    }
    value.update(changes)
    return value


def registry_with_evidence():
    registry = CampaignEvidenceRegistry()
    registry.register_evidence(EvidenceRecord(
        evidence_id="ev-001",
        source_id="synthetic:source",
        locator="fixture://cross-domain/evidence-1",
        evidence_type="synthetic_test_fixture",
        collected_at="2026-12-22T12:00:00+00:00",
        method="synthetic_fixture",
        description="Not scientific evidence.",
        source_version="1",
        license="CC0",
        transformations=[],
        reviewer="test-suite",
        metadata={"synthetic": True},
    ))
    return registry


def test_resolved_registry_evidence_keeps_mapping_proposed():
    result = assess_mapping_evidence(mapping(), registry_with_evidence())
    assert result["status"] == "PROPOSED"
    assert result["resolved_evidence"][0]["evidence_id"] == "ev-001"
    assert result["evidence_snapshot_digest"]
    assert result["evidence_support_established"] is False
    assert result["source_authenticity_established"] is False


def test_unknown_evidence_reference_blocks_mapping():
    result = assess_mapping_evidence(
        mapping(evidence_refs=["missing-evidence"]), registry_with_evidence()
    )
    assert result["status"] == "BLOCKED"
    assert result["evidence_snapshot_digest"] is None
    assert any("unresolved evidence reference" in error for error in result["errors"])


def test_duplicate_evidence_references_block_mapping():
    result = assess_mapping_evidence(
        mapping(evidence_refs=["ev-001", "ev-001"]), registry_with_evidence()
    )
    assert result["status"] == "BLOCKED"
    assert any("duplicate" in error for error in result["errors"])


def test_invalid_mapping_never_reaches_evidence_resolution():
    result = assess_mapping_evidence(
        mapping(preservation_obligations=[]), registry_with_evidence()
    )
    assert result["status"] == "BLOCKED"
    assert result["resolved_evidence"] == []
    assert result["evidence_support_established"] is False


def test_evidence_digest_changes_when_registered_record_changes():
    first = assess_mapping_evidence(mapping(), registry_with_evidence())
    registry = registry_with_evidence()
    record = registry.resolve_evidence("ev-001")
    record.description = "Changed description."
    registry.evidence["ev-001"] = record
    second = assess_mapping_evidence(mapping(), registry)
    assert first["evidence_snapshot_digest"] != second["evidence_snapshot_digest"]
