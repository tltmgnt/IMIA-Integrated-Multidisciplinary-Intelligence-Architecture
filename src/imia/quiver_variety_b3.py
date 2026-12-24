"""Exact bounded Jordan-quiver checks for dim(V)=2, dim(W)=2 (B3).

This module checks exact rational fixtures only. It is not a general
quiver-variety constructor and does not prove a global quotient identification.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from typing import TypeAlias

ExactRational: TypeAlias = Fraction | int | str
Matrix2: TypeAlias = tuple[tuple[Fraction, Fraction], tuple[Fraction, Fraction]]


def _q(value: ExactRational, name: str) -> Fraction:
    if isinstance(value, (bool, float)) or not isinstance(value, (int, Fraction, str)):
        raise TypeError(f"{name} must be an exact rational (int, Fraction, or str)")
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError(f"{name} is not a valid rational") from error


def _mat(values: tuple[tuple[ExactRational, ...], ...], name: str) -> Matrix2:
    if len(values) != 2 or any(len(row) != 2 for row in values):
        raise ValueError(f"{name} must be a 2x2 matrix")
    return (
        (_q(values[0][0], f"{name}[0][0]"), _q(values[0][1], f"{name}[0][1]")),
        (_q(values[1][0], f"{name}[1][0]"), _q(values[1][1], f"{name}[1][1]")),
    )


def _mm(a: Matrix2, b: Matrix2) -> Matrix2:
    return tuple(
        tuple(sum((a[i][k] * b[k][j] for k in range(2)), Fraction(0)) for j in range(2))
        for i in range(2)
    )  # type: ignore[return-value]


def _det(a: Matrix2) -> Fraction:
    return a[0][0] * a[1][1] - a[0][1] * a[1][0]


def _inv(a: Matrix2) -> Matrix2:
    determinant = _det(a)
    if determinant == 0:
        raise ValueError("gauge matrix must be invertible")
    return (
        (a[1][1] / determinant, -a[0][1] / determinant),
        (-a[1][0] / determinant, a[0][0] / determinant),
    )


def _commutator(x: Matrix2, y: Matrix2) -> Matrix2:
    xy, yx = _mm(x, y), _mm(y, x)
    return tuple(
        tuple(xy[i][j] - yx[i][j] for j in range(2)) for i in range(2)
    )  # type: ignore[return-value]


def _moment_map(x: Matrix2, y: Matrix2, i: Matrix2, j: Matrix2) -> Matrix2:
    commutator = _commutator(x, y)
    framing = _mm(i, j)
    return tuple(
        tuple(commutator[r][c] + framing[r][c] for c in range(2))
        for r in range(2)
    )  # type: ignore[return-value]


def _rank_two(columns: tuple[tuple[Fraction, Fraction], ...]) -> bool:
    """Return whether a finite collection of vectors spans Q^2."""
    return any(
        left[0] * right[1] - left[1] * right[0] != 0
        for index, left in enumerate(columns)
        for right in columns[index + 1 :]
    )


def _record(value: Fraction) -> dict[str, int]:
    return {"numerator": value.numerator, "denominator": value.denominator}


@dataclass(frozen=True)
class JordanQuiverB3:
    """A rational representation with dim(V)=dim(W)=2.

    X,Y are endomorphisms of V; I:W->V and J:V->W are 2x2 maps.
    The gauge group is GL(V)=GL(2); the framing space W is fixed.
    """

    x: tuple[tuple[ExactRational, ...], ...]
    y: tuple[tuple[ExactRational, ...], ...]
    i: tuple[tuple[ExactRational, ...], ...]
    j: tuple[tuple[ExactRational, ...], ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "x", _mat(self.x, "x"))
        object.__setattr__(self, "y", _mat(self.y, "y"))
        object.__setattr__(self, "i", _mat(self.i, "i"))
        object.__setattr__(self, "j", _mat(self.j, "j"))

    @property
    def moment_map(self) -> Matrix2:
        """Return [X,Y]+I*J exactly, as a 2x2 rational matrix."""
        return _moment_map(self.x, self.y, self.i, self.j)

    @property
    def moment_map_zero(self) -> bool:
        return all(value == 0 for row in self.moment_map for value in row)

    @property
    def stable(self) -> bool:
        """Check that Im(I), X Im(I), and Y Im(I) span V."""
        columns = (
            (self.i[0][0], self.i[1][0]),
            (self.i[0][1], self.i[1][1]),
        )
        generated = columns + tuple(
            (product[0][column], product[1][column])
            for matrix in (self.x, self.y)
            for product in (_mm(matrix, self.i),)
            for column in range(2)
        )
        return _rank_two(generated)

    def gauge_transform(
        self, g: tuple[tuple[ExactRational, ...], ...]
    ) -> JordanQuiverB3:
        """Apply G in GL(2): X,Y conjugate; I maps by G; J by G^-1."""
        matrix = _mat(g, "g")
        inverse = _inv(matrix)
        return JordanQuiverB3(
            x=_mm(_mm(matrix, self.x), inverse),
            y=_mm(_mm(matrix, self.y), inverse),
            i=_mm(matrix, self.i),
            j=_mm(self.j, inverse),
        )

    def evidence_input(self) -> dict[str, object]:
        return {
            key: [[_record(value) for value in row] for row in matrix]
            for key, matrix in (("x", self.x), ("y", self.y), ("i", self.i), ("j", self.j))
        }


def run_jordan_quiver_b3(problem: JordanQuiverB3) -> dict[str, object]:
    """Run finite exact checks and emit a non-proof evidence record."""
    moment = problem.moment_map
    moment_ok = problem.moment_map_zero
    stable = problem.stable
    accepted = moment_ok and stable
    result: dict[str, object] = {
        "schema": "imia.quiver-variety.jordan-b3.v1",
        "benchmark_id": "QV-JORDAN-B3",
        "input": problem.evidence_input(),
        "convention": {
            "quiver": "one vertex, one loop (Jordan quiver)",
            "dimension_vectors": {"v": [2], "w": [2]},
            "maps": "X,Y,I,J are 2x2; I:W->V; J:V->W",
            "moment_map": "[X,Y] + I*J = 0 as a 2x2 matrix",
            "stability": "the smallest X,Y-invariant subspace containing Im(I) is V",
            "base_field_for_executable_fixtures": "Q embedded in C",
            "gauge_group": "GL(V)=GL(2); W is fixed",
        },
        "checks": {
            "exact_rational_inputs": True,
            "moment_map_zero": moment_ok,
            "moment_map_value": [
                [_record(value) for value in row] for row in moment
            ],
            "generated_by_framing_stability": stable,
            "gauge_action_defined": True,
        },
        "claim_state": "COMPUTATIONALLY_SUPPORTED" if accepted else "REJECTED",
        "proof_status": "NOT_A_GENERAL_MATHEMATICAL_PROOF",
        "scope_limit": (
            "Exact rational fixture checks for dim(V)=2, dim(W)=2 only. "
            "No global quotient construction, smoothness theorem, or general "
            "Nakajima-variety result is established."
        ),
    }
    if accepted:
        result["bounded_conclusion"] = (
            "This exact fixture satisfies the matrix moment-map equation and "
            "generated-by-framing stability. No quotient coordinates or "
            "global geometric identification are inferred."
        )
    canonical = json.dumps(
        result, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    result["artifact_sha256"] = sha256(canonical).hexdigest()
    return result
