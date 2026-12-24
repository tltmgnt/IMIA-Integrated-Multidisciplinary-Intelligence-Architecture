"""B7 comparisons against a standalone exact-rational reference oracle."""
from fractions import Fraction

import pytest

from imia.quiver_variety_b2 import JordanQuiverB2
from imia.quiver_variety_b3 import JordanQuiverB3
from imia.quiver_variety_b4 import JordanQuiverB4
from imia.quiver_variety_b5 import JordanQuiverB5
from imia.quiver_variety_reference_oracle import evaluate, transform


def _fixtures():
    """Declare B2-B5 raw benchmark fixtures locally, independent of B6 helpers."""
    return [
        pytest.param(
            JordanQuiverB2(
                x=((0, 0), (1, 0)), y=((0, 0), (0, 0)),
                i=(1, 0), j=(0, 0),
            ),
            ((1, 1), (0, 1)), ((1, 0), (1, 1)), id="B2-v2-w1",
        ),
        pytest.param(
            JordanQuiverB3(
                x=((0, 0), (1, 0)), y=((0, 0), (0, 0)),
                i=((1, 0), (0, 0)), j=((0, 0), (0, 0)),
            ),
            ((1, 1), (0, 1)), ((1, 0), (1, 1)), id="B3-v2-w2",
        ),
        pytest.param(
            JordanQuiverB4(
                x=((0, 0, 0), (1, 0, 0), (0, 1, 0)),
                y=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
                i=(1, 0, 0), j=(0, 0, 0),
            ),
            ((1, 1, 0), (0, 1, 1), (0, 0, 1)),
            ((1, 0, 0), (1, 1, 0), (0, 1, 1)), id="B4-v3-w1",
        ),
        pytest.param(
            JordanQuiverB5(
                x=((0, 0, 0), (1, 0, 0), (0, 1, 0)),
                y=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
                i=((1, 0), (0, 1), (0, 0)),
                j=((0, 0, 0), (0, 0, 0)),
            ),
            ((1, 1, 0), (0, 1, 1), (0, 0, 1)),
            ((1, 0, 0), (1, 1, 0), (0, 1, 1)), id="B5-v3-w2",
        ),
    ]


def _off_shell_fixtures():
    """Declare off-shell raw inputs locally; no B6 fixture dependency."""
    return [
        pytest.param(
            JordanQuiverB2(
                x=((1, 0), (0, 0)), y=((0, 1), (0, 0)),
                i=(1, 0), j=(0, 0),
            ),
            ((1, 1), (0, 1)), id="B2-off-shell",
        ),
        pytest.param(
            JordanQuiverB3(
                x=((1, 0), (0, 0)), y=((0, 1), (0, 0)),
                i=((1, 0), (0, 0)), j=((0, 0), (0, 0)),
            ),
            ((1, 1), (0, 1)), id="B3-off-shell",
        ),
        pytest.param(
            JordanQuiverB4(
                x=((1, 0, 0), (0, 0, 0), (0, 0, 0)),
                y=((0, 1, 0), (0, 0, 0), (0, 0, 0)),
                i=(1, 0, 0), j=(0, 0, 0),
            ),
            ((1, 1, 0), (0, 1, 1), (0, 0, 1)), id="B4-off-shell",
        ),
        pytest.param(
            JordanQuiverB5(
                x=((1, 0, 0), (0, 0, 0), (0, 0, 0)),
                y=((0, 1, 0), (0, 0, 0), (0, 0, 0)),
                i=((1, 0), (0, 1), (0, 0)),
                j=((0, 0, 0), (0, 0, 0)),
            ),
            ((1, 1, 0), (0, 1, 1), (0, 0, 1)), id="B5-off-shell",
        ),
    ]


def _raw(problem):
    if isinstance(problem, (JordanQuiverB2, JordanQuiverB4)):
        return tuple((value,) for value in problem.i), (tuple(problem.j),)
    return problem.i, problem.j


def _compare(problem):
    i, j = _raw(problem)
    reference = evaluate(problem.x, problem.y, i, j)
    assert reference["moment_map"] == problem.moment_map
    assert reference["moment_map_zero"] == problem.moment_map_zero
    assert reference["stable"] == problem.stable
    return i, j, reference


def _matmul(a, b):
    return tuple(
        tuple(
            sum((Fraction(a[r][k]) * Fraction(b[k][c])
                 for k in range(len(b))), Fraction(0))
            for c in range(len(b[0]))
        )
        for r in range(len(a))
    )


def _inverse(matrix):
    n = len(matrix)
    work = [
        [Fraction(value) for value in matrix[r]]
        + [Fraction(int(r == c)) for c in range(n)]
        for r in range(n)
    ]
    for col in range(n):
        pivot = next((r for r in range(col, n) if work[r][col]), None)
        if pivot is None:
            raise ValueError("singular test gauge")
        work[col], work[pivot] = work[pivot], work[col]
        scale = work[col][col]
        work[col] = [value / scale for value in work[col]]
        for r in range(n):
            if r != col:
                factor = work[r][col]
                work[r] = [
                    work[r][c] - factor * work[col][c]
                    for c in range(2 * n)
                ]
    return tuple(tuple(work[r][n:]) for r in range(n))


@pytest.mark.parametrize("problem,g1,g2", _fixtures())
def test_b7_independent_oracle_matches_on_shell_b2_to_b5(problem, g1, g2):
    i, j, reference = _compare(problem)
    assert reference["moment_map_zero"] is True
    assert reference["stable"] is True

    expected = transform(problem.x, problem.y, i, j, g1)
    actual = problem.gauge_transform(g1)
    assert expected["x"] == actual.x
    assert expected["y"] == actual.y
    actual_i, actual_j = _raw(actual)
    assert expected["i"] == actual_i
    assert expected["j"] == actual_j

    transformed_reference = evaluate(
        expected["x"], expected["y"], expected["i"], expected["j"]
    )
    assert transformed_reference["moment_map_zero"] is True
    assert transformed_reference["stable"] is True


@pytest.mark.parametrize("problem,gauge", _off_shell_fixtures())
def test_b7_independent_oracle_recomputes_off_shell_matrix(problem, gauge):
    i, j, reference = _compare(problem)
    assert reference["moment_map_zero"] is False
    transformed = transform(problem.x, problem.y, i, j, gauge)
    after = evaluate(
        transformed["x"], transformed["y"], transformed["i"], transformed["j"]
    )
    expected = _matmul(
        _matmul(gauge, reference["moment_map"]), _inverse(gauge)
    )
    assert after["moment_map"] == expected
    assert after["moment_map_zero"] is False


def test_b7_oracle_rejects_singular_gauge():
    with pytest.raises(ValueError, match="invertible"):
        transform(
            ((1, 0), (0, 1)), ((0, 0), (0, 0)),
            ((1,), (0,)), ((0, 0),), ((1, 2), (2, 4)),
        )


@pytest.mark.parametrize("bad", [True, 0.5, float("nan")])
def test_b7_oracle_rejects_non_exact_scalars(bad):
    with pytest.raises(TypeError):
        evaluate(
            ((bad, 0), (0, 1)), ((0, 0), (0, 0)),
            ((1,), (0,)), ((0, 0),),
        )
