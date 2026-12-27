import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JSON_PATH = ROOT / "docs/research/P_VS_NP_D10_CROSS_ROUTE_SYNTHESIS.json"
MD_PATH = ROOT / "docs/research/P_VS_NP_D10_CROSS_ROUTE_SYNTHESIS.md"
D7_PATH = ROOT / "docs/research/P_VS_NP_D7_ROUTE_EXECUTION.json"
D8_PATH = ROOT / "docs/research/P_VS_NP_D8_INTERMEDIATE_THEOREM_DISCOVERY.json"
D9_PATH = ROOT / "docs/research/P_VS_NP_D9_ADVERSARIAL_THEOREM_TESTING.json"


def load():
    return json.loads(JSON_PATH.read_text(encoding="utf-8"))


def load_source(path):
    return json.loads(path.read_text(encoding="utf-8"))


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
    assert "No P=NP or P≠NP result is claimed" in content


def test_synthesis_identifiers_resolve_to_d7_d8_and_d9_sources():
    data = load()
    d7 = load_source(D7_PATH)
    d8 = load_source(D8_PATH)
    d9 = load_source(D9_PATH)
    assert {route["d7_id"] for route in data["routes"]} == {
        item["id"] for item in d7["workstreams"]
    }
    assert {item["id"] for item in data["theorem_entries"]} == {
        item["id"] for item in d8["entries"]
    }
    assert {item["id"] for item in data["attacks"]} == {
        item["id"] for item in d9["attacks"]
    }


def test_route_theorem_and_attack_edges_are_reciprocal():
    data = load()
    routes = {item["id"]: item for item in data["routes"]}
    theorems = {item["id"]: item for item in data["theorem_entries"]}
    attacks = {item["id"]: item for item in data["attacks"]}
    for route in routes.values():
        assert len(route["theorems"]) == len(set(route["theorems"]))
        assert len(route["attacks"]) == len(set(route["attacks"]))
        assert all(route_id in routes for route_id in [route["id"]])
        for theorem_id in route["theorems"]:
            assert theorem_id in theorems
            assert route["id"] in theorems[theorem_id]["routes"]
        for attack_id in route["attacks"]:
            assert attack_id in attacks
            assert route["id"] in attacks[attack_id]["routes"]
    for theorem in theorems.values():
        assert all(route_id in routes and theorem["id"] in routes[route_id]["theorems"]
                   for route_id in theorem["routes"])
    for attack in attacks.values():
        assert all(route_id in routes and attack["id"] in routes[route_id]["attacks"]
                   for route_id in attack["routes"])


def test_d7_and_d8_negative_branch_quantifiers_are_explicitly_equivalent():
    data = load()
    normalization = data["target"]["quantifier_normalization"]
    assert normalization["equivalent"] is True
    assert normalization["status"] == "NORMALIZATION_PROVED_IN_TEXT_SCHEMA_ONLY"
    assert "c > 0" in normalization["source"]
    assert "n^k" in normalization["canonical"]
    assert "c=1" in normalization["source_to_canonical"]
    assert "k+1" in normalization["canonical_to_source"]
    assert "No P=NP" in data["conclusion"]
