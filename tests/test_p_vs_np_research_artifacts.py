import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GRAPH_PATH = ROOT / "docs" / "research" / "P_VS_NP_PROOF_OBLIGATION_GRAPH.json"
D3_PATH = ROOT / "docs" / "research" / "P_VS_NP_D3_ROUTE_MATRIX.json"
D3_DOC_PATH = ROOT / "docs" / "research" / "P_VS_NP_D3_ROUTE_PORTFOLIO.md"


def test_p_vs_np_graph_preserves_both_resolution_branches():
    graph = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
    branches = {item["id"]: item for item in graph["mathematical_claim"]["complementary_resolution_branches"]}
    assert set(branches) == {"PVNP-POSITIVE", "PVNP-NEGATIVE"}
    assert "uniform deterministic" in branches["PVNP-POSITIVE"]["equivalent_target"]
    assert "not in P" in branches["PVNP-NEGATIVE"]["equivalent_target"]


def test_p_vs_np_graph_keeps_unproved_obligations_open():
    graph = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
    obligations = {item["id"]: item for item in graph["proof_obligations"]}
    assert obligations["PVNP-O-004"]["status"] == "OPEN"
    assert obligations["PVNP-O-005"]["status"] == "OPEN"
    assert obligations["PVNP-O-006"]["status"] == "OPEN"
    assert graph["governance"]["solution_claim"] is False
    assert graph["governance"]["automatic_claim_promotion"] is False


def test_p_vs_np_graph_edges_reference_existing_obligations():
    graph = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
    known = {item["id"] for item in graph["proof_obligations"]}
    for edge in graph["edges"]:
        assert edge["from"] in known
        assert edge["to"] in known


def test_p_vs_np_document_does_not_claim_a_solution():
    document = (ROOT / "docs" / "research" / "P_VS_NP_D1_D2.md").read_text(encoding="utf-8")
    assert "No new theorem, algorithm, lower bound, or solution to P versus NP is claimed." in document
    assert "Positive branch" in document
    assert "Negative branch" in document


def test_d3_routes_have_explicit_scope_and_bridge_fields():
    matrix = json.loads(D3_PATH.read_text(encoding="utf-8"))
    assert matrix["solution_claim"] is False
    assert len(matrix["routes"]) >= 6
    required = {"id", "name", "branch", "target", "known_scope", "bridge", "assumptions", "barriers", "failure_modes", "falsification"}
    for route in matrix["routes"]:
        assert required <= route.keys()
        assert route["bridge"].strip()
        assert route["falsification"].strip()
    assert matrix["governance"]["automatic_claim_promotion"] is False
    assert matrix["governance"]["both_resolution_branches_preserved"] is True


def test_d3_proof_complexity_does_not_conflate_system_specific_and_universal_bounds():
    matrix = json.loads(D3_PATH.read_text(encoding="utf-8"))
    route = next(route for route in matrix["routes"] if route["id"] == "R3")
    assert "all polynomial-time proof systems" in route["bridge"]
    assert "one system mistaken for all systems" in route["failure_modes"]


def test_d3_document_keeps_all_routes_proposed():
    document = D3_DOC_PATH.read_text(encoding="utf-8")
    assert "neither P = NP nor P != NP is claimed" in document
    assert "relativization" in document.lower()
    assert "natural proofs" in document.lower()
    assert "algebrization" in document.lower()
    assert "unrestricted bridge" in document.lower()
