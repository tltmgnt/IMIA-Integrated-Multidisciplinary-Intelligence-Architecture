import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JSON_PATH = ROOT / "docs/research/P_VS_NP_D10_CROSS_ROUTE_SYNTHESIS.json"
MD_PATH = ROOT / "docs/research/P_VS_NP_D10_CROSS_ROUTE_SYNTHESIS.md"


def load():
    return json.loads(JSON_PATH.read_text(encoding="utf-8"))


def test_all_seven_routes_and_eight_theorems_are_covered_once():
    data = load()
    assert {r["id"] for r in data["routes"]} == {f"R{i}" for i in range(1, 8)}
    assert len(data["routes"]) == 7
    assert {t["id"] for t in data["theorem_entries"]} == {
        f"D8-T{i}" for i in range(1, 9)
    }
    assert len(data["theorem_entries"]) == 8


def test_all_sixteen_d9_attacks_are_linked():
    data = load()
    attacks = data["attacks"]
    assert len(attacks) == 16
    assert {a["id"] for a in attacks} == {f"A{i}" for i in range(1, 17)}
    assert all(a["routes"] for a in attacks)


def test_open_and_conditional_theorem_statuses_are_not_promoted():
    data = load()
    theorem = {item["id"]: item for item in data["theorem_entries"]}
    assert theorem["D8-T2"]["status"] == "OPEN"
    assert theorem["D8-T5"]["status"] == "OPEN"
    assert theorem["D8-T6"]["status"] == "CONDITIONAL"
    assert theorem["D8-T8"]["status"] == "CONDITIONAL"


def test_opposing_branches_and_transfer_gates_remain_separate():
    data = load()
    routes = {item["id"]: item for item in data["routes"]}
    assert routes["R1"]["branch"] == "P_EQUALS_NP"
    assert routes["R2"]["branch"] == "P_NOT_EQUAL_NP"
    assert "D8-T5" in routes["R4"]["theorems"]
    assert "D8-T5" in routes["R6"]["theorems"]
    assert any("universal" in g["name"] for g in data["shared_obligations"])


def test_no_route_is_marked_proved_and_no_automatic_promotion():
    data = load()
    assert all("PROVED" not in route["status"] for route in data["routes"])
    governance = data["governance"]
    assert governance["automatic_claim_promotion"] is False
    assert governance["route_consensus_is_proof"] is False
    assert governance["passing_tests_implies_theorem"] is False
    assert data["solution_claim"] is False


def test_every_route_and_theorem_is_described_in_markdown():
    content = MD_PATH.read_text(encoding="utf-8")
    for identifier in [*(f"R{i}" for i in range(1, 8)),
                       *(f"D8-T{i}" for i in range(1, 9)),
                       *(f"A{i}" for i in range(1, 17))]:
        assert identifier in content
    assert "No P=NP or P!=NP result is claimed" in content
