import copy
import pytest

from imia.conjecture_strategy import plan_conjecture_proof_strategy


def conjecture():
    return {
        "claim_id": "C-1",
        "variables": {"x": {"min": 0, "max": 4}},
        "assumptions": [{"coefficients": {"x": 1}, "sense": ">=", "rhs": 0}],
        "claim": {"coefficients": {"x": 1}, "sense": ">=", "rhs": 0},
        "candidate_lemmas": [
            {"id": "nonnegative", "claim": {"coefficients": {"x": 1}, "sense": ">=", "rhs": 0},
             "strategy_hint": "INEQUALITY"},
            {"id": "at_least_two", "claim": {"coefficients": {"x": 1}, "sense": ">=", "rhs": 2},
             "strategy_hint": "INDUCTION"},
        ],
    }


def test_surviving_and_refuted_lemmas_are_distinguished():
    result = plan_conjecture_proof_strategy(conjecture())
    statuses = {item["lemma_id"]: item["assessment"] for item in result["candidate_lemmas"]}
    assert statuses["nonnegative"] == "SURVIVES_BOUNDED_SEARCH"
    assert statuses["at_least_two"] == "REFUTED_WITHIN_DECLARED_DOMAIN"
    assert result["governance"]["candidate_lemmas_proved"] is False


def test_templates_are_explicitly_unproved():
    result = plan_conjecture_proof_strategy(conjecture())
    template = result["candidate_lemmas"][0]["proof_template"]
    assert "sorry" in template
    assert result["candidate_lemmas"][0]["proof_status"] == "UNPROVED_TEMPLATE"


def test_budget_exhaustion_propagates():
    data = conjecture()
    data["variables"]["x"]["max"] = 100
    result = plan_conjecture_proof_strategy(data, max_states=2)
    assert result["candidate_lemmas"][0]["assessment"] == "SEARCH_INCOMPLETE"


def test_duplicate_lemma_ids_rejected():
    data = conjecture()
    data["candidate_lemmas"][1]["id"] = "nonnegative"
    with pytest.raises(ValueError):
        plan_conjecture_proof_strategy(data)


def test_invalid_strategy_hint_rejected():
    data = conjecture()
    data["candidate_lemmas"][0]["strategy_hint"] = "MAGIC"
    with pytest.raises(ValueError):
        plan_conjecture_proof_strategy(data)


def test_malformed_lemma_rejected():
    data = conjecture()
    data["candidate_lemmas"][0]["claim"] = None
    with pytest.raises(ValueError):
        plan_conjecture_proof_strategy(data)


def test_does_not_claim_proof_or_logical_implication():
    result = plan_conjecture_proof_strategy(conjecture())
    assert result["governance"]["conjecture_proved"] is False
    assert result["candidate_lemmas"][0]["logical_implication_from_conjecture_established"] is False
