import pytest

from imia.millennium_scope_comparator import SCOPE_FIELDS, compare_millennium_statement_scopes


def _scope(**overrides):
    result = {field: f"official {field}" for field in SCOPE_FIELDS}
    result.update(overrides)
    return result


def test_identical_scopes_are_only_structurally_aligned():
    official = _scope()
    result = compare_millennium_statement_scopes(official, dict(official), dict(official))
    assert result["structural_status"] == "STRUCTURALLY_ALIGNED"
    assert result["semantic_equivalence"] == "NOT_ASSESSED"
    assert result["proof_validity"] == "NOT_ASSESSED"
    assert result["millennium_problem_resolution"] == "NOT_ASSESSED"


def test_whitespace_is_folded_but_mathematical_wording_is_not_rewritten():
    official = _scope(quantifiers="For every   x, there exists y")
    manuscript = _scope(quantifiers="For every x, there exists y")
    result = compare_millennium_statement_scopes(official, manuscript, dict(manuscript))
    assert result["structural_status"] == "STRUCTURALLY_ALIGNED"


def test_domain_mismatch_is_reported():
    official = _scope(domain="all smooth 3D data")
    manuscript = _scope(domain="periodic smooth 3D data")
    result = compare_millennium_statement_scopes(official, manuscript, dict(manuscript))
    assert result["structural_status"] == "MISMATCH"
    assert "domain" in result["comparisons"][0]["mismatched_fields"]
    assert result["comparisons"][0]["mismatch_details"]["domain"] == {
        "official": "all smooth 3D data", "manuscript": "periodic smooth 3D data"
    }


def test_missing_hypothesis_is_incomplete_not_a_match():
    official, manuscript, lean = _scope(), _scope(), _scope()
    del lean["hypotheses"]
    result = compare_millennium_statement_scopes(official, manuscript, lean)
    assert result["structural_status"] == "INCOMPLETE"
    assert "lean.hypotheses" in result["comparisons"][1]["missing_fields"]


def test_pairwise_mismatch_takes_precedence_over_unrelated_missing_fields():
    official = _scope(domain="all smooth 3D data")
    manuscript = _scope(domain="periodic smooth 3D data")
    lean = _scope()
    del manuscript["forcing_conditions"]
    result = compare_millennium_statement_scopes(official, manuscript, lean)
    pair = result["comparisons"][0]
    assert pair["status"] == "MISMATCH"
    assert "domain" in pair["mismatched_fields"]
    assert "manuscript.forcing_conditions" in pair["missing_fields"]
    assert result["structural_status"] == "MISMATCH"


def test_blank_field_is_incomplete():
    result = compare_millennium_statement_scopes(
        _scope(initial_conditions=""), _scope(), _scope()
    )
    assert result["structural_status"] == "INCOMPLETE"


def test_unknown_fields_and_non_string_values_are_rejected():
    with pytest.raises(ValueError, match="unknown official"):
        compare_millennium_statement_scopes({**_scope(), "extra": "x"}, _scope(), _scope())
    with pytest.raises(TypeError, match="must be a string"):
        compare_millennium_statement_scopes(_scope(domain=3), _scope(), _scope())


def test_non_mapping_scope_is_rejected():
    with pytest.raises(TypeError, match="must be a mapping"):
        compare_millennium_statement_scopes([], _scope(), _scope())
