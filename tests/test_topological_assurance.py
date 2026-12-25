"""Claim-specific GUDHI cross-checks for finite Vietoris-Rips persistence."""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

pytest.importorskip("gudhi")

from imia import topological_assurance
from imia.topological_assurance import assess_vietoris_rips_persistence


def _square():
    return [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]


def test_square_filtration_and_persistence_match_gudhi_but_claim_stays_blocked():
    result = assess_vietoris_rips_persistence(
        _square(), max_edge_length=2.0, max_dimension=2
    )

    assert result["independent_match"] is True
    assert result["filtration_match"] is True
    assert result["persistence_match"] is True
    assert result["evidence"]["homology_field"] == "GF(2)"
    assert result["evidence"]["gudhi_version"]
    assert result["mathematical_assurance"]["disposition"] == "BLOCKED"
    assert "EXECUTION_NOT_REPRODUCIBLE" in result["mathematical_assurance"]["blockers"]
    assert "SOFTWARE_TESTS_NOT_PASSED" in result["mathematical_assurance"]["blockers"]
    assert "MATHEMATICAL_REVIEW_NOT_PASSED" in result["mathematical_assurance"]["blockers"]
    assert result["mathematical_assurance"]["scientific_truth_asserted"] is False
    assert result["mathematical_assurance"]["theorem_certified"] is False
    assert result["mathematical_assurance"]["epistemic_state_mutated"] is False


def test_four_dimensional_simplex_is_checked_with_explicit_full_dimension():
    points = [
        (0.0, 0.0, 0.0, 0.0),
        (1.0, 0.0, 0.0, 0.0),
        (0.0, 1.0, 0.0, 0.0),
        (0.0, 0.0, 1.0, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ]
    result = assess_vietoris_rips_persistence(
        points, max_edge_length=2.0, max_dimension=None
    )

    assert result["independent_match"] is True
    assert "R^4" in result["claim_dossier"]["domain"]
    assert result["evidence"]["realized_max_dimension"] == 4


@pytest.mark.parametrize(
    "points,threshold",
    [
        ([(0.0, 0.0), (0.0, 0.0), (1.0, 0.0), (0.0, 1.0)], 2.0),
        ([(-1.0, 0.0), (0.0, 0.0), (1.0, 0.0), (2.0, 0.0)], 3.0),
        (_square(), 1.0),
        ([(-1.0, 0.0), (0.0, 1.0), (1.0, 0.0), (0.0, -1.0)], 2.0),
    ],
    ids=["duplicate-points", "collinear", "exact-threshold", "symmetric-ties"],
)
def test_adversarial_clouds_match_gudhi(points, threshold):
    result = assess_vietoris_rips_persistence(
        points, max_edge_length=threshold, max_dimension=2
    )
    assert result["independent_match"] is True


def test_mismatch_fails_closed(monkeypatch):
    monkeypatch.setattr(
        topological_assurance,
        "persistent_homology",
        lambda _filtration: {"intervals": []},
    )
    result = assess_vietoris_rips_persistence(
        _square(), max_edge_length=2.0, max_dimension=2
    )

    assert result["independent_match"] is False
    assert result["persistence_match"] is False
    assert result["mathematical_assurance"]["disposition"] == "BLOCKED"
    assert "INDEPENDENT_CHECK_NOT_PASSED" in result["mathematical_assurance"]["blockers"]
    assert result["mathematical_assurance"]["scientific_truth_asserted"] is False


def test_generated_claim_dossier_conforms_to_shared_schema():
    result = assess_vietoris_rips_persistence(
        _square(), max_edge_length=2.0, max_dimension=2
    )
    schema_path = (
        Path(__file__).parents[1] / "schemas" / "mathematical_claim.schema.json"
    )
    schema = json.loads(schema_path.read_text(encoding="utf-8"))

    jsonschema.validate(result["claim_dossier"], schema)


def test_resource_limits_are_enforced_without_partial_assurance():
    with pytest.raises(ValueError, match="max_points"):
        assess_vietoris_rips_persistence(
            _square(), max_edge_length=2.0, max_dimension=2, max_points=3
        )



@pytest.mark.parametrize("tolerance", [0.0, -1.0, float("inf"), float("nan")])
def test_non_positive_or_non_finite_tolerance_is_rejected(tolerance):
    with pytest.raises(ValueError, match="finite positive"):
        assess_vietoris_rips_persistence(
            _square(), max_edge_length=2.0, tolerance=tolerance
        )
