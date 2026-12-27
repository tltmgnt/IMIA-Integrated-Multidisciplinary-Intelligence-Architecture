import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
JSON_PATH = ROOT / "docs" / "research" / "P_VS_NP_D7_ROUTE_EXECUTION.json"
MD_PATH = ROOT / "docs" / "research" / "P_VS_NP_D7_ROUTE_EXECUTION.md"


def load():
    return json.loads(JSON_PATH.read_text(encoding="utf-8"))


def test_d7_opens_seven_independent_workstreams():
    data = load()
    ids = {item["id"] for item in data["workstreams"]}
    assert ids == {f"D7-R{i}" for i in range(1, 8)}
    assert data["status"] == "INITIAL_WORKSTREAMS_OPEN"


def test_d7_preserves_both_branches_and_no_solution_claim():
    data = load()
    branches = {item["branch"] for item in data["workstreams"]}
    assert "P_EQUALS_NP" in branches
    assert "P_NOT_EQUAL_NP" in branches
    assert data["solution_claim"] is False
    assert data["governance"]["both_resolution_branches_preserved"] is True
    assert data["governance"]["automatic_claim_promotion"] is False


def test_each_route_has_first_task_deliverable_bridge_and_falsification():
    for route in load()["workstreams"]:
        assert route["first_task"].strip()
        assert route["deliverable"].strip()
        assert route["bridge"].strip()
        assert route["falsification"]


def test_d7_does_not_overstate_initialization_as_mathematical_progress():
    data = load()
    assert data["governance"]["route_initialization_is_not_proof"] is True
    assert all("OPEN" in item["status"] or "EXPLORATORY" in item["status"] for item in data["workstreams"])


def test_result_states_keep_failure_and_no_progress_visible():
    states = set(load()["result_states"])
    assert {"PROVED_LEMMA", "CONDITIONAL_LEMMA", "COUNTEREXAMPLE", "BLOCKED", "NO_PROGRESS"} <= states


def test_d7_document_states_open_bridges_and_scope():
    doc = MD_PATH.read_text(encoding="utf-8").lower()
    assert "does not establish p = np or p != np" in doc
    assert "all seven routes" in doc
    assert "no candidate unrestricted decider" in doc
    assert "no unrestricted lower bound" in doc
