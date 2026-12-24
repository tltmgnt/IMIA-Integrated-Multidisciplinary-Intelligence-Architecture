from fractions import Fraction

import pytest

from imia.quiver_variety_b2 import JordanQuiverB2
from imia.quiver_variety_b3 import JordanQuiverB3
from imia.quiver_variety_b4 import JordanQuiverB4
from imia.quiver_variety_b5 import JordanQuiverB5


def _matmul(a, b):
    return tuple(
        tuple(sum((a[r][k] * b[k][c] for k in range(len(b))), Fraction(0))
              for c in range(len(b[0])))
        for r in range(len(a))
    )


def _inverse(matrix):
    n = len(matrix)
    rows = [
        [Fraction(value) for value in matrix[r]]
        + [Fraction(int(r == c)) for c in range(n)]
        for r in range(n)
    ]
    for col in range(n):
        pivot = next((r for r in range(col, n) if rows[r][col]), None)
        if pivot is None:
            raise ValueError("singular test gauge")
        rows[col], rows[pivot] = rows[pivot], rows[col]
        scale = rows[col][col]
        rows[col] = [value / scale for value in rows[col]]
        for r in range(n):
            if r != col:
                factor = rows[r][col]
                rows[r] = [rows[r][c] - factor * rows[col][c]
                           for c in range(2 * n)]
    return tuple(tuple(rows[r][n:]) for r in range(n))


def _fixtures():
    return [
        pytest.param(
            JordanQuiverB2(
                x=((0, 0), (1, 0)), y=((0, 0), (0, 0)),
                i=(1, 0), j=(0, 0),
            ),
            ((1, 1), (0, 1)), ((1, 0), (1, 1)),
            id="B2-v2-w1",
        ),
        pytest.param(
            JordanQuiverB3(
                x=((0, 0), (1, 0)), y=((0, 0), (0, 0)),
                i=((1, 0), (0, 0)), j=((0, 0), (0, 0)),
            ),
            ((1, 1), (0, 1)), ((1, 0), (1, 1)),
            id="B3-v2-w2",
        ),
        pytest.param(
            JordanQuiverB4(
                x=((0, 0, 0), (1, 0, 0), (0, 1, 0)),
                y=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
                i=(1, 0, 0), j=(0, 0, 0),
            ),
            ((1, 1, 0), (0, 1, 1), (0, 0, 1)),
            ((1, 0, 0), (1, 1, 0), (0, 1, 1)),
            id="B4-v3-w1",
        ),
        pytest.param(
            JordanQuiverB5(
                x=((0, 0, 0), (1, 0, 0), (0, 1, 0)),
                y=((0, 0, 0), (0, 0, 0), (0, 0, 0)),
                i=((1, 0), (0, 1), (0, 0)),
                j=((0, 0, 0), (0, 0, 0)),
            ),
            ((1, 1, 0), (0, 1, 1), (0, 0, 1)),
            ((1, 0, 0), (1, 1, 0), (0, 1, 1)),
            id="B5-v3-w2",
        ),
    ]


@pytest.mark.parametrize("problem,g1,g2", _fixtures())
def test_b6_gauge_action_obeys_composition_and_inverse(problem, g1, g2):
    # Applying g1 and then g2 is the same as applying g2*g1.
    sequential = problem.gauge_transform(g1).gauge_transform(g2)
    composed = problem.gauge_transform(_matmul(g2, g1))
    assert sequential == composed
    assert problem.gauge_transform(g1).gauge_transform(_inverse(g1)) == problem
    assert problem.moment_map_zero is True
    assert problem.stable is True
    assert sequential.moment_map_zero is True
    assert sequential.stable is True


def _off_shell_fixtures():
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
            ((1, 1, 0), (0, 1, 1), (0, 0, 1)),
            id="B4-off-shell",
        ),
        pytest.param(
            JordanQuiverB5(
                x=((1, 0, 0), (0, 0, 0), (0, 0, 0)),
                y=((0, 1, 0), (0, 0, 0), (0, 0, 0)),
                i=((1, 0), (0, 1), (0, 0)),
                j=((0, 0, 0), (0, 0, 0)),
            ),
            ((1, 1, 0), (0, 1, 1), (0, 0, 1)),
            id="B5-off-shell",
        ),
    ]


@pytest.mark.parametrize("problem,gauge", _off_shell_fixtures())
def test_b6_full_moment_map_is_covariant_off_shell(problem, gauge):
    original = problem.moment_map
    assert any(value != 0 for row in original for value in row)
    transformed = problem.gauge_transform(gauge)
    inverse = _inverse(gauge)
    expected = _matmul(_matmul(gauge, original), inverse)
    assert transformed.moment_map == expected
    assert transformed.moment_map_zero is False


@pytest.mark.parametrize("problem,g1,g2", _fixtures())
def test_b6_raw_input_evidence_is_not_misrepresented_as_gauge_invariant(
    problem, g1, g2
):
    transformed = problem.gauge_transform(g1)
    assert transformed != problem
    # Input-dependent evidence should change; mathematical predicates should not.
    assert transformed.evidence_input() != problem.evidence_input()
    assert transformed.moment_map_zero == problem.moment_map_zero
    assert transformed.stable == problem.stable
