import pytest

from imia.quiver_variety_b5 import JordanQuiverB5, run_jordan_quiver_b5


def cyclic_fixture():
    return JordanQuiverB5(
        x=((0, 0, 0), (1, 0, 0), (0, 1, 0)),
        y=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
        i=((1, 0), (0, 1), (0, 0)),
        j=((0, 0, 0), (0, 0, 0)),
    )


def test_b5_exact_full_matrix_moment_map_and_generated_stability():
    result = run_jordan_quiver_b5(cyclic_fixture())
    assert result["claim_state"] == "COMPUTATIONALLY_SUPPORTED"
    assert result["checks"]["moment_map_zero"] is True
    assert result["checks"]["generated_by_framing_stability"] is True
    assert result["checks"]["generated_subspace_rank"] == 3


def test_b5_unstable_framing_is_rejected():
    problem = JordanQuiverB5(
        x=((1, 0, 0), (0, 2, 0), (0, 0, 3)),
        y=((0, 0, 0), (0, 1, 0), (0, 0, 1)),
        i=((1, 0), (0, 0), (0, 0)),
        j=((0, 0, 0), (0, 0, 0)),
    )
    assert run_jordan_quiver_b5(problem)["claim_state"] == "REJECTED"
    assert problem.stable is False


def test_b5_nonzero_moment_map_is_rejected():
    problem = JordanQuiverB5(
        x=((1, 0, 0), (0, 0, 0), (0, 0, 0)),
        y=((0, 1, 0), (0, 0, 0), (0, 0, 0)),
        i=((1, 0), (0, 1), (0, 0)),
        j=((0, 0, 0), (0, 0, 0)),
    )
    assert run_jordan_quiver_b5(problem)["checks"]["moment_map_zero"] is False
    assert run_jordan_quiver_b5(problem)["claim_state"] == "REJECTED"


def test_b5_gauge_transform_preserves_equations_and_stability():
    transformed = cyclic_fixture().gauge_transform(((1, 1, 0), (0, 1, 1), (0, 0, 1)))
    assert transformed.moment_map_zero is True
    assert transformed.stable is True


def test_b5_off_shell_moment_map_is_gauge_covariant():
    problem = JordanQuiverB5(
        x=((1, 0, 0), (0, 0, 0), (0, 0, 0)),
        y=((0, 1, 0), (0, 0, 0), (0, 0, 0)),
        i=((1, 0), (0, 1), (0, 0)),
        j=((0, 0, 0), (0, 0, 0)),
    )
    g = ((1, 1, 0), (0, 1, 1), (0, 0, 1))
    gi = ((1, -1, 1), (0, 1, -1), (0, 0, 1))
    transformed = problem.gauge_transform(g)
    expected = tuple(
        tuple(sum((g[r][k] * problem.moment_map[k][m] * gi[m][c]
                   for k in range(3) for m in range(3)), 0) for c in range(3))
        for r in range(3)
    )
    assert transformed.moment_map == expected


def test_b5_rejects_singular_gauge():
    with pytest.raises(ValueError, match="invertible"):
        cyclic_fixture().gauge_transform(((1, 0, 0), (0, 1, 0), (0, 0, 0)))


@pytest.mark.parametrize("bad", [0.5, float("nan"), True])
def test_b5_rejects_inexact_entries(bad):
    with pytest.raises(TypeError, match="exact rational"):
        JordanQuiverB5(
            x=((bad, 0, 0), (0, 1, 0), (0, 0, 1)),
            y=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
            i=((1, 0), (0, 1), (0, 0)),
            j=((0, 0, 0), (0, 0, 0)),
        )


def test_b5_rejects_invalid_matrix_shapes():
    with pytest.raises(ValueError, match="3x2"):
        JordanQuiverB5(
            x=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
            y=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
            i=((1,), (0,), (0,)),
            j=((0, 0, 0), (0, 0, 0)),
        )
    with pytest.raises(ValueError, match="2x3"):
        JordanQuiverB5(
            x=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
            y=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
            i=((1, 0), (0, 1), (0, 0)),
            j=((0, 0), (0, 0)),
        )


def test_b5_evidence_digest_is_deterministic():
    problem = cyclic_fixture()
    assert run_jordan_quiver_b5(problem)["artifact_sha256"] == run_jordan_quiver_b5(problem)["artifact_sha256"]
