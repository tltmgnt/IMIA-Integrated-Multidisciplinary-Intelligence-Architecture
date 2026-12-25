from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

pytest.importorskip("sympy")

from imia.symbolic_identity_assurance import assess_symbolic_polynomial_identity


def _term(coefficient, **powers):
    return {"coefficient": coefficient, "powers": powers}


def test_exact_identity_uses_sympy_and_remains_blocked_for_human_review():
    left = [
        _term({"numerator": 1, "denominator": 2}, x=2),
        _term(1, x=1),
        _term({"numerator": 1, "denominator": 2}),
    ]
    right = [
        _term({"numerator": 1, "denominator": 2}, x=2),
        _term(1, x=1),
        _term({"numerator": 1, "denominator": 2}),
    ]

    result = assess_symbolic_polynomial_identity(left, right)

    assert result["identity_holds"] is True
    assert result["independent_reference"]["name"] == "SymPy"
    assert result["mathematical_assurance"]["disposition"] == "BLOCKED"
    assert "SOFTWARE_TESTS_NOT_PASSED" in result["mathematical_assurance"]["blockers"]
    assert "MATHEMATICAL_REVIEW_NOT_PASSED" in result["mathematical_assurance"]["blockers"]
    assert result["mathematical_assurance"]["scientific_truth_asserted"] is False
    assert result["mathematical_assurance"]["theorem_certified"] is False
    assert result["mathematical_assurance"]["epistemic_state_mutated"] is False


def test_rational_coefficients_and_multiple_variables_are_compared_exactly():
    left = [
        _term({"numerator": 1, "denominator": 3}, x=2, y=1),
        _term({"numerator": 2, "denominator": 3}, x=2, y=1),
    ]
    right = [_term(1, x=2, y=1)]

    result = assess_symbolic_polynomial_identity(left, right, variables=["x", "y"])

    assert result["identity_holds"] is True
    assert result["claim_dossier"]["domain"] == "Polynomial ring Q[x, y]"
    assert result["claim_dossier"]["class_evidence"]["singularity_checks"].startswith(
        "Not applicable"
    )


def test_nonidentity_is_reported_and_fails_closed():
    result = assess_symbolic_polynomial_identity(
        [_term(1, x=2)],
        [_term(1, x=1)],
    )

    assert result["identity_holds"] is False
    assert result["mathematical_assurance"]["disposition"] == "BLOCKED"
    assert "INDEPENDENT_CHECK_NOT_PASSED" in result["mathematical_assurance"]["blockers"]
    assert "UNRESOLVED_PROOF_OBLIGATION:POLYNOMIAL_DIFFERENCE_ZERO" in (
        result["mathematical_assurance"]["blockers"]
    )


def test_variable_declaration_must_cover_all_occurring_variables():
    with pytest.raises(ValueError, match="include every variable"):
        assess_symbolic_polynomial_identity(
            [_term(1, x=1)],
            [_term(1, x=1)],
            variables=["y"],
        )


def test_polynomial_inputs_reject_negative_exponents():
    with pytest.raises(ValueError):
        assess_symbolic_polynomial_identity(
            [{"coefficient": 1, "powers": {"x": -1}}],
            [_term(1, x=1)],
        )



def test_claim_dossier_conforms_to_shared_json_schema():
    result = assess_symbolic_polynomial_identity(
        [_term(1, x=2), _term(2, x=1), _term(1)],
        [_term(1, x=2), _term(2, x=1), _term(1)],
    )
    schema_path = Path(__file__).parents[1] / "schemas" / "mathematical_claim.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))

    jsonschema.validate(result["claim_dossier"], schema)
