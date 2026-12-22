import importlib.util
import json
from pathlib import Path
import pytest
from imia.formalization_spec import FormalizationSpec, draft_from_obligation

spec = importlib.util.spec_from_file_location("formalization_builder", Path("scripts/build_millennium_formalization.py"))
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def test_draft_is_incomplete():
    item = {"id": "p:transcription", "problem_id": "p",
            "source_sha256": "a" * 64, "state": "REVIEW_REQUIRED"}
    draft = draft_from_obligation(item)
    assert draft.status == "DRAFT"
    assert "conclusion" in draft.missing_fields()
    with pytest.raises(ValueError, match="draft"):
        FormalizationSpec("p", "a" * 64, "id", status="VERIFIED").validate()
    with pytest.raises(ValueError, match="review-required"):
        draft_from_obligation({**item, "state": "VERIFIED"})


def test_build_six_drafts(tmp_path):
    items = [{"id": f"p{i}:transcription", "problem_id": f"p{i}",
              "source_sha256": "a" * 64, "state": "REVIEW_REQUIRED"} for i in range(6)]
    registry = tmp_path / "registry.json"
    registry.write_text(json.dumps({"schema": "imia.millennium.obligations.v1", "obligations": items}))
    result = builder.build(registry, tmp_path / "out.json")
    assert len(result["specifications"]) == 6
    assert all(s["status"] == "DRAFT" and s["missing_fields"] for s in result["specifications"])
    assert result["proof_validity"] == "NOT_ASSESSED"
    items.pop()
    registry.write_text(json.dumps({"schema": "imia.millennium.obligations.v1", "obligations": items}))
    with pytest.raises(ValueError, match="six distinct"):
        builder.build(registry, tmp_path / "out.json")
