import pytest

from imia.research_event_store import ResearchEventStore
from imia.scientific_memory import ScientificMemory, ScientificMemoryRecord


def test_memory_appends_immutable_records_and_preserves_lineage(tmp_path):
    memory = ScientificMemory(ResearchEventStore(tmp_path / "memory.db"), "study-1")
    first = memory.append(ScientificMemoryRecord(
        "h1", "HYPOTHESIS", {"statement": "Candidate mechanism"},
        evidence_refs=("dataset:v1",), metadata={"status": "PROPOSED"},
    ))
    second = memory.append(ScientificMemoryRecord(
        "e1", "EXPERIMENT", {"protocol": "protocol:v1"},
        parent_record_ids=("h1",),
    ))
    revision = memory.append(ScientificMemoryRecord(
        "h1-r2", "HYPOTHESIS", {"statement": "Revised mechanism"},
        parent_record_ids=("h1", "e1"), supersedes_record_id="h1",
    ))

    assert first["record_id"] == "h1"
    assert second["parent_record_ids"] == ["h1"]
    assert revision["supersedes_record_id"] == "h1"
    assert [item["record_id"] for item in memory.records()] == ["h1", "e1", "h1-r2"]
    assert memory.verify()["record_count"] == 3
    assert memory.verify()["scientific_truth_established"] is False


def test_memory_rejects_duplicate_unknown_parent_and_unknown_supersession(tmp_path):
    memory = ScientificMemory(ResearchEventStore(tmp_path / "memory.db"), "study-2")
    record = ScientificMemoryRecord("h1", "HYPOTHESIS", {"statement": "H"})
    memory.append(record)
    with pytest.raises(ValueError, match="duplicate"):
        memory.append(record)
    with pytest.raises(ValueError, match="unknown parent"):
        memory.append(ScientificMemoryRecord(
            "h2", "HYPOTHESIS", {"statement": "H2"}, parent_record_ids=("missing",)
        ))
    with pytest.raises(ValueError, match="superseded record"):
        memory.append(ScientificMemoryRecord(
            "h3", "HYPOTHESIS", {"statement": "H3"}, supersedes_record_id="missing"
        ))


def test_memory_requires_valid_record_and_keeps_evidence_references_explicit(tmp_path):
    memory = ScientificMemory(ResearchEventStore(tmp_path / "memory.db"), "study-3")
    with pytest.raises(ValueError, match="record_type"):
        memory.append(ScientificMemoryRecord("x", "UNKNOWN", {}))
    saved = memory.append(ScientificMemoryRecord(
        "d1", "DISCOVERY", {"description": "Observed pattern"},
        evidence_refs=("unresolved:evidence-id",),
    ))
    assert saved["evidence_refs"] == ["unresolved:evidence-id"]
