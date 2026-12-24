from fractions import Fraction

import pytest

from imia.quiver_varieties import JordanQuiverB0, run_jordan_quiver_b0


def test_b0_exact_fixture_reduces_to_x_y_coordinates():
    result = run_jordan_quiver_b0(
        JordanQuiverB0(x=Fraction(2, 3), y=Fraction(-5, 7), i=2, j=0)
    )
    assert result["claim_state"] == "COMPUTATIONALLY_SUPPORTED"
    assert result["checks"]["moment_map_zero"] is True
    assert result["checks"]["generated_by_framing_stability"] is True
    assert result["quotient_coordinates"]["x"] == {
        "numerator": 2, "denominator": 3
    }
    assert result["quotient_coordinates"]["y"] == {
        "numerator": -5, "denominator": 7
    }
    assert result["quotient_coordinates"]["normalized_i"] == {
        "numerator": 1, "denominator": 1
    }
    assert result["quotient_coordinates"]["normalized_j"] == {
        "numerator": 0, "denominator": 1
    }


def test_nonzero_moment_map_is_rejected():
    result = run_jordan_quiver_b0(JordanQuiverB0(x=0, y=0, i=1, j=1))
    assert result["claim_state"] == "REJECTED"
    assert result["checks"]["moment_map_zero"] is False


def test_unstable_zero_framing_is_rejected():
    result = run_jordan_quiver_b0(JordanQuiverB0(x=2, y=3, i=0, j=0))
    assert result["claim_state"] == "REJECTED"
    assert result["checks"]["generated_by_framing_stability"] is False
    assert "quotient_coordinates" not in result


def test_gauge_action_preserves_moment_map_and_stability():
    original = JordanQuiverB0(x=Fraction(1, 3), y=Fraction(2, 5), i=2, j=0)
    transformed = original.gauge_transform(Fraction(3, 2))
    assert transformed.moment_map == original.moment_map
    assert transformed.stable is original.stable
    assert transformed.canonical_coordinates()["x"] == original.canonical_coordinates()["x"]
    assert transformed.canonical_coordinates()["y"] == original.canonical_coordinates()["y"]


def test_gauge_action_rejects_zero_scalar():
    with pytest.raises(ValueError, match="non-zero"):
        JordanQuiverB0(x=0, y=0, i=1, j=0).gauge_transform(0)


def test_canonical_coordinates_require_stability_and_moment_map():
    with pytest.raises(ValueError, match="stability"):
        JordanQuiverB0(x=0, y=0, i=0, j=0).canonical_coordinates()
    with pytest.raises(ValueError, match="moment-map"):
        JordanQuiverB0(x=0, y=0, i=1, j=1).canonical_coordinates()


@pytest.mark.parametrize("value", [0.5, float("nan"), float("inf"), True])
def test_floating_point_and_boolean_inputs_are_rejected(value):
    with pytest.raises(TypeError, match="exact rational"):
        JordanQuiverB0(x=value, y=0, i=1, j=0)


def test_string_rationals_are_parsed_exactly():
    problem = JordanQuiverB0(x="2/3", y="-5/7", i="1/2", j=0)
    assert problem.x == Fraction(2, 3)
    assert problem.y == Fraction(-5, 7)
    assert problem.moment_map == 0


def test_evidence_digest_is_deterministic():
    problem = JordanQuiverB0(x=1, y=2, i=3, j=0)
    first = run_jordan_quiver_b0(problem)
    second = run_jordan_quiver_b0(problem)
    assert first["artifact_sha256"] == second["artifact_sha256"]
