from fractions import Fraction

import pytest

from imia.quiver_variety_b2 import JordanQuiverB2, run_jordan_quiver_b2


def stable_fixture():
    return JordanQuiverB2(
        x=((0, 0), (1, 0)),
        y=((0, 0), (0, 0)),
        i=(1, 0),
        j=(0, 0),
    )


def test_b2_exact_matrix_moment_map_and_cyclic_stability():
    result = run_jordan_quiver_b2(stable_fixture())
    assert result["claim_state"] == "COMPUTATIONALLY_SUPPORTED"
    assert result["checks"]["moment_map_zero"] is True
    assert result["checks"]["generated_by_framing_stability"] is True
    assert result["convention"]["dimension_vectors"] == {"v": [2], "w": [1]}


def test_b2_nonzero_matrix_moment_map_is_rejected():
    problem = JordanQuiverB2(
        x=((1, 0), (0, 0)),
        y=((0, 1), (0, 0)),
        i=(1, 0),
        j=(0, 0),
    )
    result = run_jordan_quiver_b2(problem)
    assert result["claim_state"] == "REJECTED"
    assert result["checks"]["moment_map_zero"] is False


def test_b2_noncyclic_framing_is_rejected():
    problem = JordanQuiverB2(
        x=((1, 0), (0, 2)),
        y=((0, 0), (0, 1)),
        i=(1, 0),
        j=(0, 0),
    )
    result = run_jordan_quiver_b2(problem)
    assert result["claim_state"] == "REJECTED"
    assert result["checks"]["generated_by_framing_stability"] is False


def test_b2_gauge_transform_preserves_moment_map_and_stability():
    problem = stable_fixture()
    transformed = problem.gauge_transform(((1, 1), (0, 1)))
    assert transformed.moment_map_zero is True
    assert transformed.stable is True
    assert run_jordan_quiver_b2(transformed)["claim_state"] == "COMPUTATIONALLY_SUPPORTED"


def test_b2_rejects_singular_gauge_matrix():
    with pytest.raises(ValueError, match="invertible"):
        stable_fixture().gauge_transform(((1, 2), (2, 4)))


@pytest.mark.parametrize("bad", [0.5, float("nan"), True])
def test_b2_rejects_inexact_matrix_entries(bad):
    with pytest.raises(TypeError, match="exact rational"):
        JordanQuiverB2(
            x=((bad, 0), (0, 1)),
            y=((0, 0), (0, 0)),
            i=(1, 0),
            j=(0, 0),
        )


def test_b2_rejects_wrong_matrix_and_vector_shapes():
    with pytest.raises(ValueError, match="2x2"):
        JordanQuiverB2(x=((1,), (0, 1)), y=((0, 0), (0, 0)), i=(1, 0), j=(0, 0))
    with pytest.raises(ValueError, match="length 2"):
        JordanQuiverB2(x=((0, 0), (0, 0)), y=((0, 0), (0, 0)), i=(1,), j=(0, 0))


def test_b2_digest_is_deterministic():
    problem = stable_fixture()
    assert run_jordan_quiver_b2(problem)["artifact_sha256"] == (
        run_jordan_quiver_b2(problem)["artifact_sha256"]
    )
