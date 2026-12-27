import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
D4_PATH = ROOT / "docs" / "research" / "P_VS_NP_D4_INTERMEDIATE_THEOREMS.json"
D4_DOC_PATH = ROOT / "docs" / "research" / "P_VS_NP_D4_INTERMEDIATE_THEOREMS.md"


def test_d4_has_parallel_positive_and_negative_theorem_tracks():
    data = json.loads(D4_PATH.read_text(encoding="utf-8"))
    ids = {item["id"] for item in data["tracks"]}
    assert {"A0", "A1", "A2", "A3", "B1", "B2", "B3"} <= ids
    assert data["solution_claim"] is False
    assert data["governance"]["both_resolution_branches_preserved"] is True


def test_d4_open_targets_have_quantifiers_models_and_falsification():
    data = json.loads(D4_PATH.read_text(encoding="utf-8"))
    for item in data["tracks"]:
        assert item["quantifiers"].strip()
        assert item["model"].strip()
        assert item["implication"].strip()
        assert item["falsification"].strip()
    open_ids = {"A2", "A3", "B2", "B3"}
    by_id = {item["id"]: item for item in data["tracks"]}
    assert all(by_id[item]["state"].startswith("OPEN") for item in open_ids)


def test_d4_does_not_confuse_nonuniform_circuits_with_uniform_polynomial_time():
    data = json.loads(D4_PATH.read_text(encoding="utf-8"))
    assert data["governance"]["nonuniform_circuits_imply_uniform_P"] is False
    b2 = next(item for item in data["tracks"] if item["id"] == "B2")
    assert "every n" in b2["quantifiers"]
    assert "P/poly" in b2["implication"]


def test_d4_document_preserves_scope_and_no_solution_claim():
    doc = D4_DOC_PATH.read_text(encoding="utf-8")
    assert "no new algorithm, lower bound, or resolution" in doc
    assert "uniform" in doc.lower()
    assert "nonuniform" in doc.lower()
    assert "all n" in doc.lower() or "every n" in doc.lower()
