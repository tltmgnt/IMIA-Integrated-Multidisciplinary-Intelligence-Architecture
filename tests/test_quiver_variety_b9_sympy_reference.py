"""B9: independent SymPy reference checks for bounded Jordan-quiver data.

SymPy performs the matrix algebra and invariant-span calculation independently
of the project's Fraction-based reference oracle. Fixtures are finite and
seeded; this is computational differential evidence, not a geometric proof.
"""
from __future__ import annotations

import random
from fractions import Fraction

import pytest

sp = pytest.importorskip(
    "sympy", reason="optional SymPy Jordan-quiver differential dependency"
)

from imia.quiver_variety_reference_oracle import evaluate, transform


def _sympy_matrix(values):
    """Convert exact Python rationals without passing through binary floats."""
    rows = []
    for row_index, row in enumerate(values):
        converted = []
        for column_index, value in enumerate(row):
            if isinstance(value, (bool, float)) or not isinstance(
                value, (int, Fraction, str)
            ):
                raise TypeError(
                    f"matrix[{row_index}][{column_index}] must be exact rational"
                )
            converted.append(sp.Rational(str(value)) if isinstance(value, str)
                             else sp.Rational(value.numerator, value.denominator)
                             if isinstance(value, Fraction) else sp.Integer(value))
        rows.append(converted)
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("matrix must be non-empty and rectangular")
    return sp.Matrix(rows)


def _fraction_matrix(matrix):
    return tuple(
        tuple(Fraction(int(matrix[r, c].p), int(matrix[r, c].q))
              for c in range(matrix.cols))
        for r in range(matrix.rows)
    )


def _sympy_reference(x_values, y_values, i_values, j_values):
    """Compute moment map and full framing-generated span using SymPy."""
    x, y = (_sympy_matrix(value) for value in (x_values, y_values))
    i, j = (_sympy_matrix(value) for value in (i_values, j_values))
    n = x.rows
    if x.shape != (n, n) or y.shape != (n, n):
        raise ValueError("x and y must be square matrices of equal size")
    if i.rows != n or j.cols != n or i.cols != j.rows:
        raise ValueError("framing maps must have shapes n-by-w and w-by-n")

    moment = x * y - y * x + i * j
    basis = i.columnspace()
    while True:
        expanded = basis + [x * vector for vector in basis]
        expanded += [y * vector for vector in basis]
        next_basis = sp.Matrix.hstack(*expanded).columnspace() if expanded else []
        if len(next_basis) == len(basis):
            break
        basis = next_basis

    return {
        "moment_map": _fraction_matrix(moment),
        "moment_map_zero": moment == sp.zeros(n, n),
        "generated_rank": len(basis),
        "stable": len(basis) == n,
    }


def _fixtures(seed=20261224, count=96):
    rng = random.Random(seed)

    def q():
        return Fraction(rng.randint(-5, 5), rng.randint(1, 7))

    for index in range(count):
        n, w = 2 + index % 3, 1 + (index // 3) % 2
        x = tuple(tuple(q() for _ in range(n)) for _ in range(n))
        y = tuple(tuple(q() for _ in range(n)) for _ in range(n))
        i = tuple(tuple(q() for _ in range(w)) for _ in range(n))
        j = tuple(tuple(q() for _ in range(n)) for _ in range(w))
        # Upper-triangular with nonzero diagonal: invertible by construction.
        gauge = tuple(
            tuple(
                Fraction(rng.choice((-3, -2, -1, 1, 2, 3)))
                if row == col else q() if row < col else Fraction(0)
                for col in range(n)
            )
            for row in range(n)
        )
        yield {"case_id": f"b9-{seed}-{index:03d}", "x": x, "y": y,
               "i": i, "j": j, "gauge": gauge}


def test_b9_sympy_matches_independent_exact_rational_oracle():
    fixtures = list(_fixtures())
    assert len(fixtures) == 96
    assert len({fixture["case_id"] for fixture in fixtures}) == 96

    for fixture in fixtures:
        raw = {key: fixture[key] for key in ("x", "y", "i", "j")}
        expected = evaluate(**raw)
        actual = _sympy_reference(raw["x"], raw["y"], raw["i"], raw["j"])
        assert actual == expected, fixture["case_id"]


def test_b9_sympy_gauge_action_and_moment_map_covariance():
    for fixture in _fixtures(seed=991, count=48):
        raw = {key: fixture[key] for key in ("x", "y", "i", "j")}
        gauge = _sympy_matrix(fixture["gauge"])
        inverse = gauge.inv()
        x, y = (_sympy_matrix(raw[key]) for key in ("x", "y"))
        i, j = (_sympy_matrix(raw[key]) for key in ("i", "j"))

        changed = {
            "x": _fraction_matrix(gauge * x * inverse),
            "y": _fraction_matrix(gauge * y * inverse),
            "i": _fraction_matrix(gauge * i),
            "j": _fraction_matrix(j * inverse),
        }
        before = _sympy_reference(raw["x"], raw["y"], raw["i"], raw["j"])
        after = _sympy_reference(changed["x"], changed["y"], changed["i"], changed["j"])
        before_moment = _sympy_matrix(before["moment_map"])
        expected_moment = _fraction_matrix(gauge * before_moment * inverse)

        assert after["moment_map"] == expected_moment
        assert after["moment_map_zero"] == before["moment_map_zero"]
        assert after["generated_rank"] == before["generated_rank"]
        assert after["stable"] == before["stable"]

        oracle_changed = transform(**raw, gauge=fixture["gauge"])
        assert oracle_changed["x"] == changed["x"]
        assert oracle_changed["y"] == changed["y"]
        assert oracle_changed["i"] == changed["i"]
        assert oracle_changed["j"] == changed["j"]


def test_b9_sympy_handles_zero_framing_and_nonzero_moment_map():
    x = ((Fraction(0), Fraction(1)), (Fraction(0), Fraction(0)))
    y = ((Fraction(0), Fraction(0)), (Fraction(0), Fraction(0)))
    i = ((Fraction(0),), (Fraction(0),))
    j = ((Fraction(0), Fraction(0)),)
    result = _sympy_reference(x, y, i, j)
    assert result["moment_map_zero"] is True
    assert result["generated_rank"] == 0
    assert result["stable"] is False

    off_shell = _sympy_reference(
        ((1, 0), (0, 0)), ((0, 1), (0, 0)),
        ((1,), (0,)), ((0, 0),),
    )
    assert off_shell["moment_map_zero"] is False


def test_b9_sympy_rejects_non_exact_values_and_singular_gauge():
    with pytest.raises(TypeError, match="exact rational"):
        _sympy_matrix(((True, 0),))
    with pytest.raises(TypeError, match="exact rational"):
        _sympy_matrix(((0.5, 1),))
    with pytest.raises(sp.matrices.exceptions.NonInvertibleMatrixError):
        sp.Matrix(((1, 2), (2, 4))).inv()
