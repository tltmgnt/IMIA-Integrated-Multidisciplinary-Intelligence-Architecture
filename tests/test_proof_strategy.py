import importlib.util
import json
from pathlib import Path
import pytest
from imia.proof_strategy import Node, Strategy, draft_strategy

H = "a" * 64


def test_graph_validation():
    Strategy("p", H, "a", (Node("a", "A", ("b",)), Node("b", "B"))).validate()
    with pytest.raises(ValueError, match="circular"):
        Strategy("p", H, "a", (Node("a", "A", ("a",)),)).validate()
    with pytest.raises(ValueError, match="unknown"):
        Strategy("p", H, "a", (Node("a", "A", ("b",)),)).validate()
    with pytest.raises(ValueError, match="unreachable"):
        Strategy("p", H, "a", (Node("a", "A"), Node("b", "B"))).validate()
    with pytest.raises(ValueError, match="duplicate"):
        Strategy("p", H, "a", (Node("a", "A"), Node("a", "B"))).validate()


def test_draft_only():
    assert draft_strategy("p", H, "a").status == "DRAFT"
    with pytest.raises(ValueError, match="draft"):
        Strategy("p", H, "a", (Node("a", "A"),), "VERIFIED").validate()


def test_build(tmp_path):
    spec = importlib.util.spec_from_file_location("builder", Path("scripts/build_millennium_strategies.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    path = tmp_path / "drafts.json"
    data = {"schema": "imia.millennium.formalization-drafts.v1",
            "specifications": [{"problem_id": str(i), "source_sha256": H,
                                "obligation_id": str(i), "status": "DRAFT"} for i in range(6)]}
    path.write_text(json.dumps(data))
    result = mod.build(path, tmp_path / "out.json")
    assert len(result["strategies"]) == 6
    assert result["proof_validity"] == "NOT_ASSESSED"
    data["specifications"].pop()
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="six distinct"):
        mod.build(path, tmp_path / "out.json")
