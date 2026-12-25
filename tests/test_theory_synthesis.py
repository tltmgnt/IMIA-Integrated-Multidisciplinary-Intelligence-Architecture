import pytest

from imia.research_event_store import ResearchEventStore
from imia.scientific_memory import ScientificMemory, ScientificMemoryRecord
from imia.theory_synthesis import synthesize_competing_theories


def _memory(path):
    memory = ScientificMemory(ResearchEventStore(path), "theory-study")
    memory.append(ScientificMemoryRecord(
        "h-a", "HYPOTHESIS", {"statement": "mechanism A"},
        evidence_refs=("study:1", "study:2"),
    ))
    memory.append(ScientificMemoryRecord(
        "h-b", "HYPOTHESIS", {"statement": "mechanism B"},
        evidence_refs=("study:2", "study:3"),
    ))
    memory.append(ScientificMemoryRecord(
        "h-c", "THEORY_REVISION", {"statement": "revised mechanism A"},
        parent_record_ids=("h-a",), supersedes_record_id="h-a",
        evidence_refs=("study:4",),
    ))
    return memory


def test_synthesis_preserves_competing_and_superseded_theories(tmp_path):
    memory = _memory(tmp_path / "memory.db")
    before = memory.records()
    result = synthesize_competing_theories(
        memory, ["h-a", "h-b", "h-c"],
        relations=[{"source_id": "h-a", "target_id": "h-b", "relation": "CONTRADICTS"}],
    )
    assert [item["record_id"] for item in result["theories"]] == ["h-a", "h-b", "h-c"]
    assert result["relations"][0]["relation"] == "CONTRADICTS"
    assert result["shared_evidence_refs"] == ["study:2"]
    assert result["preserved_record_ids"] == ["h-a", "h-b", "h-c"]
    assert result["records_mutated"] is False
    assert result["contradictions_inferred"] is False
    assert result["scientific_truth_established"] is False
    assert memory.records() == before


def test_synthesis_does_not_infer_conflict_from_different_evidence(tmp_path):
    result = synthesize_competing_theories(
        _memory(tmp_path / "memory.db"), ["h-a", "h-b"]
    )
    assert result["relations"] == []
    assert result["shared_evidence_refs"] == ["study:2"]


@pytest.mark.parametrize("ids", [[], ["h-a", "h-a"], ["missing"], ["h-a", "bad"]])
def test_synthesis_rejects_invalid_or_unknown_record_ids(tmp_path, ids):
    with pytest.raises(ValueError):
        synthesize_competing_theories(_memory(tmp_path / "memory.db"), ids)


def test_synthesis_rejects_invalid_relation_endpoints_and_types(tmp_path):
    memory = _memory(tmp_path / "memory.db")
    with pytest.raises(ValueError, match="endpoints"):
        synthesize_competing_theories(
            memory, ["h-a", "h-b"],
            relations=[{"source_id": "h-a", "target_id": "h-c", "relation": "CONTRADICTS"}],
        )
    with pytest.raises(ValueError, match="unsupported"):
        synthesize_competing_theories(
            memory, ["h-a", "h-b"],
            relations=[{"source_id": "h-a", "target_id": "h-b", "relation": "PROVES"}],
        )
    with pytest.raises(ValueError, match="exactly"):
        synthesize_competing_theories(
            memory, ["h-a", "h-b"],
            relations=[{
                "source_id": "h-a", "target_id": "h-b",
                "relation": "CONTRADICTS", "score": "1",
            }],
        )


@pytest.mark.parametrize(
    "relation",
    [
        {"source_id": [], "target_id": "h-b", "relation": "CONTRADICTS"},
        {"source_id": "h-a", "target_id": [], "relation": "CONTRADICTS"},
        {"source_id": "h-a", "target_id": "h-b", "relation": []},
    ],
)
def test_synthesis_rejects_non_string_relation_fields(tmp_path, relation):
    with pytest.raises(ValueError, match="non-empty strings"):
        synthesize_competing_theories(
            _memory(tmp_path / "memory.db"), ["h-a", "h-b"],
            relations=[relation],
        )


def test_synthesis_rejects_non_theory_memory_records(tmp_path):
    memory = _memory(tmp_path / "memory.db")
    memory.append(ScientificMemoryRecord("e1", "EXPERIMENT", {"protocol": "p"}))
    with pytest.raises(ValueError, match="not hypotheses"):
        synthesize_competing_theories(memory, ["e1"])
