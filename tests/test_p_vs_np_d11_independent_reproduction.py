import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/research/P_VS_NP_D11_INDEPENDENT_REPRODUCTION.json"
DOC = ROOT / "docs/research/P_VS_NP_D11_INDEPENDENT_REPRODUCTION.md"
SCHEMA = ROOT / "schemas/research_reproduction_record.schema.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_registry_has_six_unique_pending_reproduction_cases():
    data = load(REGISTRY)
    records = data["records"]
    assert len(records) == 6
    assert len({item["id"] for item in records}) == 6
    assert {item["id"] for item in records} == {
        f"D11-R{i:02d}" for i in range(1, 7)
    }
    assert all(item["reproduction_state"] == "NOT_STARTED" for item in records)


def test_reproduction_states_and_evidence_classes_are_closed_sets():
    data = load(REGISTRY)
    assert set(data["reproduction_states"]) == {
        "NOT_STARTED", "IN_PROGRESS", "REPRODUCED_SAME_RESULT",
        "REPRODUCED_WITH_DIFFERENCES", "FAILED", "BLOCKED", "REVIEWED"
    }
    assert set(data["evidence_classes"]) == {
        "COMPUTATIONAL_REPRODUCTION", "FORMAL_REPLAY",
        "INDEPENDENT_DERIVATION", "STATEMENT_FIDELITY_REVIEW"
    }
    assert all(item["reproduction_state"] in data["reproduction_states"]
               for item in data["records"])
    assert all(item["evidence_class"] in data["evidence_classes"]
               for item in data["records"])


def test_no_reproduction_or_theorem_is_falsely_claimed_complete():
    data = load(REGISTRY)
    assert data["solution_claim"] is False
    assert data["claim_state"] == "PROPOSED"
    assert data["governance"]["automatic_claim_promotion"] is False
    assert data["governance"]["ci_replay_is_independent_mathematical_reproduction"] is False
    assert data["governance"]["lean_replay_implies_statement_fidelity"] is False
    assert data["governance"]["finite_computation_proves_unrestricted_theorem"] is False


def test_reproduction_transition_graph_is_explicit_and_fail_closed():
    transitions = load(REGISTRY)["reproduction_transitions"]
    assert set(transitions) == {
        "NOT_STARTED", "IN_PROGRESS", "REPRODUCED_SAME_RESULT",
        "REPRODUCED_WITH_DIFFERENCES", "FAILED", "BLOCKED", "REVIEWED"
    }
    assert transitions["NOT_STARTED"] == ["IN_PROGRESS", "BLOCKED"]
    assert "REVIEWED" in transitions["REPRODUCED_SAME_RESULT"]
    assert transitions["FAILED"] == []
    assert transitions["REVIEWED"] == []
    assert load(REGISTRY)["governance"]["state_transition_history_append_only"] is True
    assert load(REGISTRY)["governance"]["reopening_requires_new_attempt_record"] is True


def test_every_reproduction_case_has_scope_method_and_falsification():
    for record in load(REGISTRY)["records"]:
        assert record["claim_id"]
        assert record["scope"]
        assert record["independent_method"]
        assert record["expected_result"]
        assert record["falsification_checks"]
        assert record["limitations"]


def test_d10_ci_lineage_is_final_head_only_and_successful():
    lineage = load(REGISTRY)["d10_ci_lineage"]
    assert lineage["pr"] == 903
    assert lineage["final_head"] == "6ac862e42283bf58728617b1e867989984555b76"
    assert lineage["merged_commit"] == "f9f75683ac2a45476ea0f4ca66651c95ef724417"
    assert lineage["final_head_workflows"] == 8
    assert lineage["successful_workflows"] == 8
    assert lineage["failed_workflows"] == 0


def test_schema_requires_provenance_and_review_fields():
    schema = load(SCHEMA)
    required = set(schema["required"])
    assert {
        "record_id", "claim_id", "statement_digest", "source_commit",
        "dependency_digests", "independent_method", "toolchain",
        "commands", "artifact_digest", "reviewer",
        "independent_review_reference"
    } <= required
    assert schema["additionalProperties"] is False


def test_markdown_describes_all_cases_and_separates_replay_from_reproduction():
    content = DOC.read_text(encoding="utf-8")
    for index in range(1, 7):
        assert f"D11-R0{index}" in content
    assert "replay, not independent mathematical reproduction" in content
    assert "No P=NP or P≠NP result is claimed" in content
