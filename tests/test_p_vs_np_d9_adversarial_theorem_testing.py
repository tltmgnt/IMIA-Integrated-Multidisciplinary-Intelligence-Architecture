import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JSON_PATH = ROOT / "docs/research/P_VS_NP_D9_ADVERSARIAL_THEOREM_TESTING.json"
MD_PATH = ROOT / "docs/research/P_VS_NP_D9_ADVERSARIAL_THEOREM_TESTING.md"


def load():
    return json.loads(JSON_PATH.read_text(encoding="utf-8"))


def test_attack_register_has_sixteen_unique_cases():
    data = load()
    attacks = data["attacks"]
    assert len(attacks) == 16
    assert len({item["id"] for item in attacks}) == 16
    assert {item["id"] for item in attacks} == {
        f"A{i}" for i in range(1, 17)
    }


def test_core_quantifier_uniformity_and_encoding_attacks_exist():
    data = load()
    by_id = {item["id"]: item for item in data["attacks"]}
    assert by_id["A1"]["target"] == "D8-T2"
    assert "uniformity" in by_id["A2"]["attack"]
    assert "encoding" in by_id["A4"]["attack"]
    assert "simulation" in by_id["A9"]["attack"]


def test_positive_and_negative_routes_are_both_preserved():
    data = load()
    assert data["governance"]["both_p_vs_np_branches_retained"] is True
    by_id = {item["id"]: item for item in data["attacks"]}
    assert "D7-R1" in by_id["A14"]["target"]
    assert "D7-R2" in by_id["A14"]["target"]


def test_no_automatic_promotion_or_test_to_theorem_inference():
    data = load()
    governance = data["governance"]
    assert governance["automatic_mathematical_promotion"] is False
    assert governance["passing_tests_implies_theorem"] is False
    assert governance["survived_attacks_means_proved"] is False


def test_promotion_requires_independent_reconstruction_and_exact_review():
    data = load()
    gates = data["promotion_gates"]
    proof_review = next(g for g in gates if g["to"] == "PROOF_REVIEW")
    proved = next(g for g in gates if g["to"] == "PROVED_LEMMA")
    assert "independent_reconstruction" in proof_review["requires"]
    assert "exact_statement_checked" in proved["requires"]
    assert "no_unreviewed_gaps" in proved["requires"]


def test_document_covers_every_attack_and_disclaims_resolution():
    content = MD_PATH.read_text(encoding="utf-8")
    for index in range(1, 17):
        assert f"A{index}" in content
    assert "No P=NP or P!=NP result is claimed" in content
