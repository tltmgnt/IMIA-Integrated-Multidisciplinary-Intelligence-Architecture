import pytest

from imia.lemma_discovery import plan_lemma_discovery, screen_candidate_lemma

def candidate(candidate_id="L1", **extra):
    item = {
        "candidate_id": candidate_id, "problem_id": "p-vs-np",
        "statement": "If x is nonnegative then x >= 0",
        "proof_strategy": "unfold definitions and discharge arithmetic",
        "premises": [{"coefficients": {"x": 1}, "sense": ">=", "rhs": 0}],
        "conclusion": {"coefficients": {"x": 1}, "sense": ">=", "rhs": 0},
        "proof_obligations": ["formalize integer order"],
        "depends_on": [], "declared_priority": 1,
    }
    item.update(extra)
    return item

def plan(candidates=None, assignments=None):
    return plan_lemma_discovery(
        problem_id="p-vs-np", target_statement="P = NP or P != NP",
        target_digest="a" * 64,
        candidates=candidates if candidates is not None else [candidate()],
        assignments=assignments if assignments is not None else [{"x": -1}, {"x": 0}, {"x": 2}],
    )

def test_valid_candidate_survives_bounded_screen_without_becoming_proof():
    result = plan()
    row = result["ranked_candidates"][0]
    assert row["bounded_screen"]["status"] == "SURVIVES_BOUNDED_SCREEN"
    assert result["governance"]["universal_validity_established"] is False
    assert result["governance"]["proof_constructed"] is False

def test_counterexample_refutes_encoded_implication_on_supplied_domain():
    item = candidate(
        premises=[{"coefficients": {"x": 1}, "sense": ">=", "rhs": 0}],
        conclusion={"coefficients": {"x": 1}, "sense": ">", "rhs": 0},
    )
    result = screen_candidate_lemma(item, [{"x": 0}, {"x": 1}])
    assert result["status"] == "REFUTED_WITHIN_DECLARED_DOMAIN"
    assert result["counterexample_count"] == 1

def test_no_applicable_cases_is_not_treated_as_survival():
    result = screen_candidate_lemma(candidate(), [{"x": -4}])
    assert result["status"] == "NO_APPLICABLE_CASES"

def test_dependency_order_is_prerequisite_first():
    first = candidate("A")
    second = candidate("B", depends_on=["A"])
    result = plan([second, first])
    assert result["dependency_order"] == ["A", "B"]

def test_dependency_cycle_is_rejected():
    first = candidate("A", depends_on=["B"])
    second = candidate("B", depends_on=["A"])
    with pytest.raises(ValueError, match="cycle"):
        plan([first, second])

def test_unknown_dependency_is_rejected():
    with pytest.raises(ValueError, match="unknown candidate dependencies"):
        plan([candidate("A", depends_on=["missing"])])

def test_duplicate_candidate_id_is_rejected():
    with pytest.raises(ValueError, match="duplicate candidate_id"):
        plan([candidate("A"), candidate("A")])

def test_wrong_problem_id_is_rejected():
    with pytest.raises(ValueError, match="does not match"):
        plan([candidate(problem_id="riemann-hypothesis")])

def test_malformed_relation_is_rejected():
    item = candidate(conclusion={"coefficients": {"x": 1.5}, "sense": ">", "rhs": 0})
    with pytest.raises(ValueError, match="coefficients must be integers"):
        screen_candidate_lemma(item, [{"x": 1}])

def test_missing_assignment_variable_is_rejected():
    with pytest.raises(ValueError, match="missing variables"):
        screen_candidate_lemma(candidate(), [{"y": 1}])

def test_ranking_is_deterministic_and_priority_breaks_ties():
    low = candidate("B", declared_priority=1)
    high = candidate("A", declared_priority=9)
    result = plan([low, high])
    assert [x["candidate_id"] for x in result["ranked_candidates"]] == ["A", "B"]
    assert result == plan([low, high])

def test_refuted_candidate_is_not_selected_for_proof_attempt():
    item = candidate(
        premises=[{"coefficients": {"x": 1}, "sense": ">=", "rhs": 0}],
        conclusion={"coefficients": {"x": 1}, "sense": ">", "rhs": 0},
    )
    result = plan([item], [{"x": 0}])
    assert result["selected_candidate_ids"] == []
    assert result["ranked_candidates"][0]["disposition"] == "REVISE_OR_REJECT_CANDIDATE"

def test_invalid_target_digest_is_rejected():
    with pytest.raises(ValueError, match="64-character"):
        plan_lemma_discovery(problem_id="p-vs-np", target_statement="P vs NP",
                             target_digest="bad", candidates=[candidate()])

def test_assessment_digest_is_deterministic():
    assert plan() == plan()
