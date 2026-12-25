import copy

import pytest

from imia.research_event_store import ResearchEventStore
from imia.scientific_memory import ScientificMemory, ScientificMemoryRecord
from imia.scientific_memory_transfer import (
    export_memory,
    import_memory,
    validate_bundle,
)


def _source_memory(path):
    memory = ScientificMemory(ResearchEventStore(path), "source-study")
    memory.append(ScientificMemoryRecord(
        "h1", "HYPOTHESIS", {"statement": "candidate mechanism"},
        evidence_refs=("dataset:v1",),
    ))
    memory.append(ScientificMemoryRecord(
        "e1", "EXPERIMENT", {"protocol": "protocol:v1"},
        parent_record_ids=("h1",), evidence_refs=("receipt:1",),
    ))
    memory.append(ScientificMemoryRecord(
        "o1", "OUTCOME", {"result": "not decisive"},
        parent_record_ids=("h1", "e1"),
    ))
    memory.append(ScientificMemoryRecord(
        "h2", "HYPOTHESIS", {"statement": "revised candidate"},
        parent_record_ids=("h1", "o1"), supersedes_record_id="h1",
    ))
    return memory


def test_controlled_export_import_preserves_order_lineage_and_integrity(tmp_path):
    source = _source_memory(tmp_path / "source.db")
    bundle = export_memory(source)
    assert validate_bundle(bundle) == source.records()

    target_store = ResearchEventStore(tmp_path / "restored.db")
    result = import_memory(target_store, bundle, target_session_id="restored-study")
    restored = ScientificMemory(target_store, "restored-study")

    assert [r["record_id"] for r in restored.records()] == ["h1", "e1", "o1", "h2"]
    assert restored.records() == source.records()
    assert result["record_count"] == 4
    assert result["storage_valid"] is True
    assert result["scientific_truth_established"] is False
    assert restored.verify()["storage_integrity"]["head_digest"] == result["target_head_digest"]


def test_export_is_deterministic_for_unchanged_verified_memory(tmp_path):
    memory = _source_memory(tmp_path / "source.db")
    assert export_memory(memory) == export_memory(memory)


def test_import_rejects_modified_bundle_before_writing(tmp_path):
    source = _source_memory(tmp_path / "source.db")
    bundle = copy.deepcopy(export_memory(source))
    bundle["records"][0]["content"]["statement"] = "tampered"

    target = ResearchEventStore(tmp_path / "target.db")
    with pytest.raises(ValueError, match="digest mismatch"):
        import_memory(target, bundle, target_session_id="target")
    assert target.read_events("target") == []


def test_import_rejects_unsupported_schema_and_invalid_lineage(tmp_path):
    source = _source_memory(tmp_path / "source.db")
    bundle = export_memory(source)
    bad_schema = copy.deepcopy(bundle)
    bad_schema["schema"] = "imia.scientific-memory-export.v99"
    with pytest.raises(ValueError, match="unsupported"):
        validate_bundle(bad_schema)

    bad_lineage = copy.deepcopy(bundle)
    bad_lineage["records"][1]["parent_record_ids"] = ["missing"]
    from imia.research_event_store import canonical_json
    import hashlib
    bad_lineage["records_sha256"] = hashlib.sha256(
        canonical_json(bad_lineage["records"]).encode("utf-8")
    ).hexdigest()
    with pytest.raises(ValueError, match="missing parent"):
        validate_bundle(bad_lineage)


def test_import_never_overwrites_existing_target_session(tmp_path):
    source = _source_memory(tmp_path / "source.db")
    target_store = ResearchEventStore(tmp_path / "target.db")
    target = ScientificMemory(target_store, "target")
    target.append(ScientificMemoryRecord("existing", "DISCOVERY", {"note": "keep"}))

    with pytest.raises(ValueError, match="must be empty"):
        import_memory(target_store, export_memory(source), target_session_id="target")
    assert [r["record_id"] for r in target.records()] == ["existing"]


def test_bundle_rejects_non_array_references_and_unrecognized_record_fields(tmp_path):
    source = _source_memory(tmp_path / "source.db")
    bundle = export_memory(source)
    malformed_refs = copy.deepcopy(bundle)
    malformed_refs["records"][0]["evidence_refs"] = "dataset:v1"
    from imia.research_event_store import canonical_json
    import hashlib
    malformed_refs["records_sha256"] = hashlib.sha256(
        canonical_json(malformed_refs["records"]).encode("utf-8")
    ).hexdigest()
    with pytest.raises(ValueError, match="references must be arrays"):
        validate_bundle(malformed_refs)

    malformed_fields = copy.deepcopy(bundle)
    malformed_fields["records"][0]["unexpected"] = "ignored?"
    malformed_fields["records_sha256"] = hashlib.sha256(
        canonical_json(malformed_fields["records"]).encode("utf-8")
    ).hexdigest()
    with pytest.raises(ValueError, match="record fields"):
        validate_bundle(malformed_fields)
