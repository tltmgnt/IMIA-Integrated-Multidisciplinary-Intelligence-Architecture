import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LEAN = ROOT / "formal" / "lean" / "IMIA" / "PvsNPAssurance.lean"
AGGREGATE = ROOT / "formal" / "lean" / "IMIA.lean"
MANIFEST = ROOT / "docs" / "research" / "P_VS_NP_D5_FORMAL_ASSURANCE.json"
DOC = ROOT / "docs" / "research" / "P_VS_NP_D5_FORMAL_ASSURANCE.md"


def test_d5_lean_module_is_in_aggregate_build():
    source = LEAN.read_text(encoding="utf-8")
    aggregate = AGGREGATE.read_text(encoding="utf-8")
    assert "pvnp_A1_two_stage_runtime_composition" in source
    assert "pvnp_abstract_np_complete_anchor" in source
    assert "import IMIA.PvsNPAssurance" in aggregate
    assert "sorry" not in source
    assert "admit" not in source


def test_d5_manifest_preserves_open_obligations_and_scope():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["solution_claim"] is False
    formalized = {item["id"] for item in manifest["formalized"]}
    assert "D4-A1" in formalized
    assert "D1-NP-COMPLETE-ANCHOR" in formalized
    open_ids = {item["id"] for item in manifest["not_formalized"]}
    assert {"D4-B1", "D4-A2", "D4-A3", "D4-B2", "D4-B3"} <= open_ids
    assert manifest["governance"]["automatic_claim_promotion"] is False


def test_d5_document_does_not_overstate_abstract_formalization():
    doc = DOC.read_text(encoding="utf-8")
    assert "does not itself encode 3SAT" in doc
    assert "No unrestricted 3SAT circuit lower bound" in doc
    assert "no new P-versus-NP result" in doc
