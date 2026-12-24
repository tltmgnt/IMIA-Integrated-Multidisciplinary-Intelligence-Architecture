from fractions import Fraction

import pytest

from imia.quiver_varieties import JordanQuiverB1, run_jordan_quiver_b1


def test_b1_u0_chart_has_exact_t_star_p1_coordinates():
    problem = JordanQuiverB1(
        x=Fraction(2, 3), y=Fraction(-1, 5),
        i=(2, 4), j=(-6, 3),
    )
    result = run_jordan_quiver_b1(problem)
    assert result["claim_state"] == "COMPUTATIONALLY_SUPPORTED"
    chart = result["quotient_chart"]
    assert chart["chart"] == "U0"
    assert chart["base_coordinate_z"] == {"numerator": 2, "denominator": 1}
    assert chart["cotangent_coordinate_p"] == {"numerator": 6, "denominator": 1}
    assert chart["normalized_i"] == [
        {"numerator": 1, "denominator": 1},
        {"numerator": 2, "denominator": 1},
    ]
    assert chart["normalized_j"] == [
        {"numerator": -12, "denominator": 1},
        {"numerator": 6, "denominator": 1},
    ]


def test_b1_u1_chart_when_first_framing_coordinate_is_zero():
    problem = JordanQuiverB1(x=0, y=1, i=(0, 3), j=(2, 0))
    result = run_jordan_quiver_b1(problem)
    chart = result["quotient_chart"]
    assert chart["chart"] == "U1"
    assert chart["base_coordinate_z"] == {"numerator": 0, "denominator": 1}
    assert chart["cotangent_coordinate_p"] == {"numerator": 6, "denominator": 1}
    assert chart["normalized_i"] == [
        {"numerator": 0, "denominator": 1},
        {"numerator": 1, "denominator": 1},
    ]
    assert chart["normalized_j"] == [
        {"numerator": 6, "denominator": 1},
        {"numerator": 0, "denominator": 1},
    ]


def test_b1_nonzero_moment_map_is_rejected():
    result = run_jordan_quiver_b1(JordanQuiverB1(x=0, y=0, i=(1, 0), j=(1, 0)))
    assert result["claim_state"] == "REJECTED"
    assert result["checks"]["moment_map_zero"] is False
    assert "quotient_chart" not in result


def test_b1_zero_framing_is_unstable():
    result = run_jordan_quiver_b1(JordanQuiverB1(x=0, y=0, i=(0, 0), j=(0, 0)))
    assert result["claim_state"] == "REJECTED"
    assert result["checks"]["generated_by_framing_stability"] is False


def test_b1_gauge_action_preserves_moment_map_and_chart():
    problem = JordanQuiverB1(x="1/3", y="2/5", i=(2, 4), j=(-6, 3))
    transformed = problem.gauge_transform("3/2")
    assert transformed.moment_map == problem.moment_map
    assert transformed.stable is problem.stable
    original_chart = problem.canonical_chart()
    transformed_chart = transformed.canonical_chart()
    original_normalizer = original_chart.pop("normalizing_gauge_scalar")
    transformed_normalizer = transformed_chart.pop("normalizing_gauge_scalar")
    assert transformed_chart == original_chart
    original_scale = Fraction(
        original_normalizer["numerator"], original_normalizer["denominator"]
    )
    transformed_scale = Fraction(
        transformed_normalizer["numerator"], transformed_normalizer["denominator"]
    )
    assert transformed_scale == original_scale / Fraction(3, 2)


def test_b1_zero_gauge_scalar_is_rejected():
    problem = JordanQuiverB1(x=0, y=0, i=(1, 0), j=(0, 0))
    with pytest.raises(ValueError, match="non-zero"):
        problem.gauge_transform(0)


@pytest.mark.parametrize("bad", [0.25, float("nan"), float("inf"), True])
def test_b1_rejects_inexact_scalars(bad):
    with pytest.raises(TypeError, match="exact rational"):
        JordanQuiverB1(x=bad, y=0, i=(1, 0), j=(0, 0))


def test_b1_rejects_wrong_framing_vector_lengths():
    with pytest.raises(ValueError, match="length 2"):
        JordanQuiverB1(x=0, y=0, i=(1,), j=(0, 0))


def test_b1_chart_requires_moment_map_and_stability():
    with pytest.raises(ValueError, match="moment-map"):
        JordanQuiverB1(x=0, y=0, i=(1, 0), j=(1, 0)).canonical_chart()
    with pytest.raises(ValueError, match="stability"):
        JordanQuiverB1(x=0, y=0, i=(0, 0), j=(0, 0)).canonical_chart()


def test_b1_digest_is_deterministic():
    problem = JordanQuiverB1(x=1, y=2, i=(1, 1), j=(1, -1))
    assert run_jordan_quiver_b1(problem)["artifact_sha256"] == (
        run_jordan_quiver_b1(problem)["artifact_sha256"]
    )
