from dataclasses import replace
import pytest
from imia.statement_correspondence import StatementStructure, compare_statements

S = StatementStructure("For every integer n, n = n", ("integer",),
                       ("forall n",), ())


def test_identical_structure_still_requires_review():
    result = compare_statements("o", S, S)
    assert not result.discrepancies
    assert result.semantic_status == "REVIEW_REQUIRED"
    assert result.proof_validity == "NOT_ASSESSED"


@pytest.mark.parametrize("field,value", [
    ("statement", "There exists an integer"),
    ("definitions", ("real",)),
    ("quantifiers", ("exists n",)),
    ("assumptions", ("n > 0",)),
])
def test_differences(field, value):
    result = compare_statements("o", S, replace(S, **{field: value}))
    assert "different " + field in result.discrepancies
    assert result.semantic_status == "REVIEW_REQUIRED"


def test_missing_identity_and_statement():
    with pytest.raises(ValueError):
        compare_statements("", S, S)
    assert "missing statement" in compare_statements(
        "o", S, replace(S, statement="")).discrepancies
