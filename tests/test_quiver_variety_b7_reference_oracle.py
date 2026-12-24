"""B7 comparisons against a standalone exact-rational reference oracle."""
from fractions import Fraction

import pytest

from imia.quiver_variety_b2 import JordanQuiverB2
from imia.quiver_variety_b3 import JordanQuiverB3
from imia.quiver_variety_b4 import JordanQuiverB4
from imia.quiver_variety_b5 import JordanQuiverB5
from imia.quiver_variety_b6_metamorphic import _fixtures, _off_shell_fixtures
from imia.quiver_variety_reference_oracle import evaluate, transform


def _raw(problem):
    if isinstance(problem, JordanQuiverB2):
        return (tuple((v,) for v in problem.i),
                (tuple(problem.j),))
    return problem.i, problem.j


def _compare(problem):
    i, j = _raw(problem)
    reference = evaluate(problem.x, problem.y, i, j)
    assert reference["moment_map"] == problem.moment_map
    assert reference["moment_map_zero"] == problem.moment_map_zero
    assert reference["stable"] == problem.stable
    return i, j, reference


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
    after = evaluate(transformed["x"], transformed["y"],
                     transformed["i"], transformed["j"])
    assert after["moment_map"] == tuple(
        tuple(sum((Fraction(gauge[r][k]) * reference["moment_map"][k][m]
                   * Fraction(_inverse_entry(gauge, m, c))
                   for k in range(len(gauge)) for m in range(len(gauge))),
                  Fraction(0))
              for c in range(len(gauge)))
        for r in range(len(gauge))
    )
    assert after["moment_map_zero"] is False


def _inverse_entry(gauge, row, col):
    from imia.quiver_variety_reference_oracle import _exact_matrix, _inverse

    return _inverse(_exact_matrix(gauge, "gauge"))[row][col]


def test_b7_oracle_rejects_singular_gauge():
    with pytest.raises(ValueError, match="invertible"):
        transform(((1, 0), (0, 1)), ((0, 0), (0, 0)),
                  ((1,), (0,)), ((0, 0),), ((1, 2), (2, 4)))


@pytest.mark.parametrize("bad", [True, 0.5, float("nan")])
def test_b7_oracle_rejects_non_exact_scalars(bad):
    with pytest.raises(TypeError):
        evaluate(((bad, 0), (0, 1)), ((0, 0), (0, 0)),
                 ((1,), (0,)), ((0, 0),))
