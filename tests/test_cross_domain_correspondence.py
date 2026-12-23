import pytest

from imia.cross_domain_correspondence import (
    assess_mapping, assess_mapping_set, canonical_digest, validate_mapping,
)


def mapping(**changes):
    value = {
        "mapping_id": "map-001",
        "source_domain": "algebra",
        "target_domain": "topology",
        "source_pattern_id": "kernel-structure",
        "target_pattern_id": "invariant-structure",
        "relation": "STRUCTURAL_CORRESPONDENCE",
        "rationale": "Synthetic fixture: compare declared structure only.",
        "assumptions": ["Definitions are fixed for this review."],
        "preservation_obligations": ["Show which operation is preserved."],
        "evidence_refs": ["synthetic:evidence-1"],
        "proposer_id": "synthetic:proposer",
    }
    value.update(changes)
    return value


def test_valid_mapping_remains_proposed_not_equivalent():
    result = assess_mapping(mapping())
    assert result["status"] == "PROPOSED"
    assert result["equivalence_established"] is False
    assert result["theorem_verified"] is False
    assert result["mapping_digest"] == canonical_digest(mapping())
    assert result["required_next_steps"]


def test_missing_preservation_obligation_blocks_mapping():
    result = assess_mapping(mapping(preservation_obligations=[]))
    assert result["status"] == "BLOCKED"
    assert any("preservation_obligations" in error for error in result["errors"])


def test_same_domain_mapping_is_not_cross_domain():
    errors = validate_mapping(mapping(target_domain="Algebra"))
    assert any("must be distinct" in error for error in errors)


def test_unsupported_relation_blocks_mapping():
    result = assess_mapping(mapping(relation="EQUIVALENT"))
    assert result["status"] == "BLOCKED"


def test_non_json_value_blocks_mapping():
    result = assess_mapping(mapping(assumptions=[object()]))
    assert result["status"] == "BLOCKED"
    assert any("canonical JSON" in error for error in result["errors"])


def test_duplicate_mapping_ids_block_all_duplicates():
    result = assess_mapping_set([mapping(), mapping(source_pattern_id="other")])
    assert result["blocked_count"] == 2
    assert result["proposed_count"] == 0
    assert all(item["status"] == "BLOCKED" for item in result["mappings"])


def test_mapping_set_requires_list():
    with pytest.raises(TypeError):
        assess_mapping_set({})


def test_deterministic_mapping_digest():
    first = assess_mapping(mapping())
    second = assess_mapping(mapping())
    assert first["mapping_digest"] == second["mapping_digest"]


def test_no_mapping_set_can_claim_equivalence_or_theorem_proof():
    result = assess_mapping_set([mapping()])
    assert result["equivalence_established"] is False
    assert result["theorem_verified"] is False
