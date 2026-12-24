import pytest

from imia.quiver_variety_b3 import JordanQuiverB3, run_jordan_quiver_b3


def stable_rank_one_fixture():
    return JordanQuiverB3(
        x=((0, 0), (1, 0)),
        y=((0, 0), (0, 0)),
        i=((1, 0), (0, 0)),
        j=((0, 0), (0, 0)),
    )


def test_b3_exact_matrix_framing_moment_map_and_cyclic_stability():
    result = run_jordan_quiver_b3(stable_rank_one_fixture())
    assert result["claim_state"] == "COMPUTATIONALLY_SUPPORTED"
    assert result["checks"]["moment_map_zero"] is True
    assert result["checks"]["generated_by_framing_stability"] is True
    assert result["convention"]["dimension_vectors"] == {"v": [2], "w": [2]}


def test_b3_full_rank_framing_is_stable_without_x_or_y_expansion():
    problem = JordanQuiverB3(
        x=((0, 0), (0, 0)),
        y=((0, 0), (0, 0)),
        i=((1, 0), (0, 1)),
        j=((0, 0), (0, 0)),
    )
    assert problem.stable is True
    assert run_jordan_quiver_b3(problem)["claim_state"] == "COMPUTATIONALLY_SUPPORTED"


def test_b3_nonzero_matrix_moment_map_is_rejected():
    problem = JordanQuiverB3(
        x=((1, 0), (0, 0)),
        y=((0, 1), (0, 0)),
        i=((1, 0), (0, 0)),
        j=((0, 0), (0, 0)),
    )
    result = run_jordan_quiver_b3(problem)
    assert result["claim_state"] == "REJECTED"
    assert result["checks"]["moment_map_zero"] is False


def test_b3_noncyclic_framing_is_rejected():
    problem = JordanQuiverB3(
        x=((1, 0), (0, 2)),
        y=((0, 0), (0, 1)),
        i=((1, 0), (0, 0)),
        j=((0, 0), (0, 0)),
    )
    result = run_jordan_quiver_b3(problem)
    assert result["claim_state"] == "REJECTED"
    assert result["checks"]["generated_by_framing_stability"] is False


def test_b3_gauge_transform_preserves_moment_map_zero_and_stability():
    problem = stable_rank_one_fixture()
    transformed = problem.gauge_transform(((1, 1), (0, 1)))
    assert transformed.moment_map_zero is True
    assert transformed.stable is True
    assert run_jordan_quiver_b3(transformed)["claim_state"] == "COMPUTATIONALLY_SUPPORTED"


def test_b3_moment_map_is_gauge_covariant_even_off_shell():
    problem = JordanQuiverB3(
        x=((1, 0), (0, 0)),
        y=((0, 1), (0, 0)),
        i=((1, 0), (0, 0)),
        j=((0, 0), (0, 0)),
    )
    gauge = ((1, 1), (0, 1))
    transformed = problem.gauge_transform(gauge)
    inverse = ((1, -1), (0, 1))
    expected = tuple(
        tuple(value for value in row) for row in (
            (problem.moment_map[0][0], problem.moment_map[0][1]),
            (problem.moment_map[1][0], problem.moment_map[1][1]),
        )
    )
    conjugated = tuple(
        tuple(
            sum((gauge[r][k] * expected[k][m] * inverse[m][c]
                 for k in range(2) for m in range(2)), 0)
            for c in range(2)
        )
        for r in range(2)
    )
    assert transformed.moment_map == conjugated


def test_b3_rejects_singular_gauge_matrix():
    with pytest.raises(ValueError, match="invertible"):
        stable_rank_one_fixture().gauge_transform(((1, 2), (2, 4)))


@pytest.mark.parametrize("bad", [0.5, float("nan"), True])
def test_b3_rejects_inexact_matrix_entries(bad):
    with pytest.raises(TypeError, match="exact rational"):
        JordanQuiverB3(
            x=((bad, 0), (0, 1)),
            y=((0, 0), (0, 0)),
            i=((1, 0), (0, 1)),
            j=((0, 0), (0, 0)),
        )


def test_b3_rejects_wrong_matrix_shapes():
    with pytest.raises(ValueError, match="2x2"):
        JordanQuiverB3(
            x=((1,), (0, 1)),
            y=((0, 0), (0, 0)),
            i=((1, 0), (0, 1)),
            j=((0, 0), (0, 0)),
        )


def test_b3_digest_is_deterministic():
    problem = stable_rank_one_fixture()
    assert run_jordan_quiver_b3(problem)["artifact_sha256"] == (
        run_jordan_quiver_b3(problem)["artifact_sha256"]
    )
