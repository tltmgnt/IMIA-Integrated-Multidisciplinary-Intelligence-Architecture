import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "docs/research/P_VS_NP_D8_INTERMEDIATE_THEOREM_DISCOVERY.json"
DOC = ROOT / "docs/research/P_VS_NP_D8_INTERMEDIATE_THEOREM_DISCOVERY.md"


def test_d8_register_has_eight_unique_theorem_entries():
    data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    entries = data["entries"]
    assert len(entries) == 8
    assert len({entry["id"] for entry in entries}) == 8
    assert {entry["id"] for entry in entries} == {
        f"D8-T{i}" for i in range(1, 9)
    }


def test_circuit_lower_bound_keeps_unrestricted_quantifiers():
    data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    target = next(item for item in data["entries"] if item["id"] == "D8-T2")
    statement = target["quantifiers"]
    assert "for every integer k" in statement
    assert "for all n>=N_k" in statement
    assert "every circuit" in statement
    assert "unrestricted_circuit_model" in target["critical_obligations"]


def test_both_positive_and_negative_routes_remain_unresolved():
    data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    by_id = {item["id"]: item for item in data["entries"]}
    assert by_id["D8-T1"]["status"] == "bridge"
    assert by_id["D8-T2"]["status"] == "open"
    assert "No P=NP or P!=NP result" in data["conclusion"]


def test_researchos_governance_fails_closed():
    data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    governance = data["governance"]
    assert governance["automatic_promotion"] is False
    assert governance["finite_experiments_prove_unrestricted_claims"] is False
    assert governance["rust_tests_are_lean_proofs"] is False
    assert "PROVED_LEMMA" in governance["allowed_outcomes"]


def test_human_readable_register_documents_all_entries():
    content = DOC.read_text(encoding="utf-8")
    for index in range(1, 9):
        assert f"D8-T{index}" in content
    assert "No P=NP or P!=NP result is claimed" in content
