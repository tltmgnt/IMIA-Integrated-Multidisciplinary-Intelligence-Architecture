import pytest

from imia.quiver_variety_b4 import JordanQuiverB4, run_jordan_quiver_b4


def cyclic_fixture():
    return JordanQuiverB4(
        x=((0, 0, 0), (1, 0, 0), (0, 1, 0)),
        y=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
        i=(1, 0, 0),
        j=(0, 0, 0),
    )


def test_b4_exact_moment_map_and_cyclic_stability():
    result = run_jordan_quiver_b4(cyclic_fixture())
    assert result["claim_state"] == "COMPUTATIONALLY_SUPPORTED"
    assert result["checks"]["moment_map_zero"] is True
    assert result["checks"]["generated_by_framing_stability"] is True
    assert result["checks"]["generated_subspace_rank"] == 3


def test_b4_full_vector_closure_is_stable():
    problem = JordanQuiverB4(
        x=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
        y=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
        i=(1, 0, 0),
        j=(0, 0, 0),
    )
    assert problem.stable is False
    assert run_jordan_quiver_b4(problem)["claim_state"] == "REJECTED"


def test_b4_nonzero_moment_map_is_rejected():
    problem = JordanQuiverB4(
        x=((1, 0, 0), (0, 0, 0), (0, 0, 0)),
        y=((0, 1, 0), (0, 0, 0), (0, 0, 0)),
        i=(1, 0, 0),
        j=(0, 0, 0),
    )
    result = run_jordan_quiver_b4(problem)
    assert result["claim_state"] == "REJECTED"
    assert result["checks"]["moment_map_zero"] is False


def test_b4_unstable_invariant_line_is_rejected():
    problem = JordanQuiverB4(
        x=((1, 0, 0), (0, 2, 0), (0, 0, 3)),
        y=((0, 0, 0), (0, 1, 0), (0, 0, 1)),
        i=(1, 0, 0),
        j=(0, 0, 0),
    )
    assert run_jordan_quiver_b4(problem)["checks"]["generated_by_framing_stability"] is False


def test_b4_gauge_transform_preserves_moment_map_and_stability():
    problem = cyclic_fixture()
    gauge = ((1, 1, 0), (0, 1, 1), (0, 0, 1))
    transformed = problem.gauge_transform(gauge)
    assert transformed.moment_map_zero is True
    assert transformed.stable is True
    assert run_jordan_quiver_b4(transformed)["claim_state"] == "COMPUTATIONALLY_SUPPORTED"


def test_b4_moment_map_is_gauge_covariant_off_shell():
    problem = JordanQuiverB4(
        x=((1, 0, 0), (0, 0, 0), (0, 0, 0)),
        y=((0, 1, 0), (0, 0, 0), (0, 0, 0)),
        i=(1, 0, 0),
        j=(0, 0, 0),
    )
    gauge = ((1, 1, 0), (0, 1, 1), (0, 0, 1))
    transformed = problem.gauge_transform(gauge)
    inverse = ((1, -1, 1), (0, 1, -1), (0, 0, 1))
    expected = tuple(
        tuple(
            sum((gauge[r][k] * problem.moment_map[k][m] * inverse[m][c]
                 for k in range(3) for m in range(3)), 0)
            for c in range(3)
        )
        for r in range(3)
    )
    assert transformed.moment_map == expected


def test_b4_rejects_singular_gauge():
    with pytest.raises(ValueError, match="invertible"):
        cyclic_fixture().gauge_transform(((1, 0, 0), (0, 1, 0), (0, 0, 0)))


@pytest.mark.parametrize("bad", [0.5, float("nan"), True])
def test_b4_rejects_inexact_entries(bad):
    with pytest.raises(TypeError, match="exact rational"):
        JordanQuiverB4(
            x=((bad, 0, 0), (0, 1, 0), (0, 0, 1)),
            y=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
            i=(1, 0, 0),
            j=(0, 0, 0),
        )


def test_b4_rejects_invalid_shapes():
    with pytest.raises(ValueError, match="3x3"):
        JordanQuiverB4(
            x=((1, 0), (0, 1), (0, 0)),
            y=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
            i=(1, 0, 0),
            j=(0, 0, 0),
        )
    with pytest.raises(ValueError, match="length 3"):
        JordanQuiverB4(
            x=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
            y=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
            i=(1, 0),
            j=(0, 0, 0),
        )


def test_b4_digest_is_deterministic():
    problem = cyclic_fixture()
    assert run_jordan_quiver_b4(problem)["artifact_sha256"] == run_jordan_quiver_b4(problem)["artifact_sha256"]
