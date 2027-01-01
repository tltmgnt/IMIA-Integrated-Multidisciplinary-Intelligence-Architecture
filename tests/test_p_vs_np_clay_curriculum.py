import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JSON_PATH = ROOT / "research/p-vs-np/CLAY_CURRICULUM.json"
SCHEMA_PATH = ROOT / "research/p-vs-np/CLAY_CURRICULUM.schema.json"
MD_PATH = ROOT / "research/p-vs-np/CLAY_CURRICULUM_36_WEEK.md"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_curriculum_is_open_and_never_claims_a_solution():
    data = load(JSON_PATH)
    assert data["problem_status"] == "OPEN"
    assert data["solution_claimed"] is False
    assert data["governance"]["solution_claimed"] is False
    assert data["governance"]["automatic_claim_promotion"] is False


def test_both_resolution_routes_have_exact_quantified_targets():
    data = load(JSON_PATH)
    branches = {item["id"]: item for item in data["branches"]}
    assert {"EQUALITY", "SEPARATION", "INTERMEDIATE"} == set(branches)
    assert "fixed c,k" in branches["EQUALITY"]["target"]
    assert "every deterministic polynomial-time" in branches["SEPARATION"]["target"]


def test_tga_gap_vector_is_structured_not_a_progress_score():
    data = load(JSON_PATH)
    dimensions = {item["id"] for item in data["tga_omega"]["dimensions"]}
    assert dimensions == {"G_s", "G_c", "G_d", "G_k", "G_e"}
    assert "not a calibrated scalar metric" in data["tga_omega"]["definition"]


def test_ten_work_packages_and_twelve_milestones_are_complete():
    data = load(JSON_PATH)
    assert [item["id"] for item in data["work_packages"]] == [
        f"WP-{i:02d}" for i in range(1, 11)
    ]
    assert [item["id"] for item in data["milestones"]] == [
        f"M{i}" for i in range(1, 13)
    ]
    assert data["milestones"][0]["weeks"] == "1-3"
    assert data["milestones"][-1]["weeks"] == "34-36"


def test_tect_x_gates_and_agent_governance_fail_closed():
    data = load(JSON_PATH)
    assert [gate["id"] for gate in data["tect_x"]["gates"]] == [
        f"G{i}" for i in range(7)
    ]
    rules = data["tect_x"]["rules"]
    assert any("generator self-approval" in rule for rule in rules)
    assert any("Finite search" in rule for rule in rules)
    assert data["governance"]["tests_imply_theorem"] is False
    assert data["governance"]["lean_build_implies_statement_fidelity"] is False


def test_existing_research_authorities_are_reused():
    data = load(JSON_PATH)
    linked = data["linked_existing_authorities"]
    assert linked["claim_register"].endswith("CLAIM_REGISTER.json")
    assert linked["proof_obligation_graph"].endswith("P_VS_NP_PROOF_OBLIGATION_GRAPH.json")
    assert linked["evidence_protocol"].endswith("EVIDENCE_PROTOCOL.md")
    assert linked["lean_reduction_interface"].endswith("ManyOneReduction.lean")


def test_schema_and_curriculum_document_agree_on_scope():
    data = load(JSON_PATH)
    schema = load(SCHEMA_PATH)
    markdown = MD_PATH.read_text(encoding="utf-8")
    assert schema["properties"]["problem_status"]["const"] == "OPEN"
    assert schema["properties"]["solution_claimed"]["const"] is False
    for token in ("WP-01", "WP-10", "M12", "G6", "EQUALITY", "SEPARATION"):
        assert token in markdown
        assert token in json.dumps(data)
    assert "No P=NP or P≠NP result" not in markdown or data["solution_claimed"] is False
