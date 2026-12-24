"""Exact bounded Jordan-quiver checks for dim(V)=2, dim(W)=1 (B2).

This module checks exact rational fixtures. It is not a general quiver-variety
constructor and does not prove a global quotient identification.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from typing import TypeAlias

ExactRational: TypeAlias = Fraction | int | str
Vector2: TypeAlias = tuple[Fraction, Fraction]
Matrix2: TypeAlias = tuple[tuple[Fraction, Fraction], tuple[Fraction, Fraction]]


def _q(value: ExactRational, name: str) -> Fraction:
    if isinstance(value, (bool, float)) or not isinstance(value, (int, Fraction, str)):
        raise TypeError(f"{name} must be an exact rational (int, Fraction, or str)")
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError(f"{name} is not a valid rational") from error


def _vec(values: tuple[ExactRational, ...], name: str) -> Vector2:
    if len(values) != 2:
        raise ValueError(f"{name} must have length 2")
    return (_q(values[0], f"{name}[0]"), _q(values[1], f"{name}[1]"))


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


def _mv(a: Matrix2, v: Vector2) -> Vector2:
    return tuple(sum((a[i][k] * v[k] for k in range(2)), Fraction(0)) for i in range(2))  # type: ignore[return-value]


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


def _moment_map(x: Matrix2, y: Matrix2, i: Vector2, j: Vector2) -> Matrix2:
    commutator = _commutator(x, y)
    return tuple(
        tuple(commutator[r][c] + i[r] * j[c] for c in range(2))
        for r in range(2)
    )  # type: ignore[return-value]


def _record(value: Fraction) -> dict[str, int]:
    return {"numerator": value.numerator, "denominator": value.denominator}


@dataclass(frozen=True)
class JordanQuiverB2:
    """A rational representation with dim(V)=2 and dim(W)=1.

    X,Y are endomorphisms of V; I:W->V is a column vector and
    J:V->W is a row vector. Matrices are stored as immutable tuples.
    """

    x: tuple[tuple[ExactRational, ...], ...]
    y: tuple[tuple[ExactRational, ...], ...]
    i: tuple[ExactRational, ...]
    j: tuple[ExactRational, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "x", _mat(self.x, "x"))
        object.__setattr__(self, "y", _mat(self.y, "y"))
        object.__setattr__(self, "i", _vec(self.i, "i"))
        object.__setattr__(self, "j", _vec(self.j, "j"))

    @property
    def moment_map(self) -> Matrix2:
        """Return [X,Y]+I*J exactly, as a 2x2 rational matrix."""
        return _moment_map(self.x, self.y, self.i, self.j)

    @property
    def moment_map_zero(self) -> bool:
        return all(value == 0 for row in self.moment_map for value in row)

    @property
    def stable(self) -> bool:
        """Check cyclic stability by spanning I, XI, and YI in dimension 2."""
        if self.i == (0, 0):
            return False
        for candidate in (_mv(self.x, self.i), _mv(self.y, self.i)):
            if self.i[0] * candidate[1] - self.i[1] * candidate[0] != 0:
                return True
        return False

    def gauge_transform(
        self, g: tuple[tuple[ExactRational, ...], ...]
    ) -> JordanQuiverB2:
        """Apply G in GL(2): X,Y conjugate; I maps by G; J by G^-1."""
        matrix = _mat(g, "g")
        inverse = _inv(matrix)
        return JordanQuiverB2(
            x=_mm(_mm(matrix, self.x), inverse),
            y=_mm(_mm(matrix, self.y), inverse),
            i=_mv(matrix, self.i),
            j=tuple(
                sum((self.j[k] * inverse[k][column] for k in range(2)), Fraction(0))
                for column in range(2)
            ),
        )

    def evidence_input(self) -> dict[str, object]:
        return {
            "x": [[_record(value) for value in row] for row in self.x],
            "y": [[_record(value) for value in row] for row in self.y],
            "i": [_record(value) for value in self.i],
            "j": [_record(value) for value in self.j],
        }


def run_jordan_quiver_b2(problem: JordanQuiverB2) -> dict[str, object]:
    """Run finite exact checks and emit a non-proof evidence record."""
    moment = problem.moment_map
    moment_ok = problem.moment_map_zero
    stable = problem.stable
    accepted = moment_ok and stable
    result: dict[str, object] = {
        "schema": "imia.quiver-variety.jordan-b2.v1",
        "benchmark_id": "QV-JORDAN-B2",
        "input": problem.evidence_input(),
        "convention": {
            "quiver": "one vertex, one loop (Jordan quiver)",
            "dimension_vectors": {"v": [2], "w": [1]},
            "maps": "X,Y are 2x2; I is 2x1; J is 1x2",
            "moment_map": "[X,Y] + I*J = 0 as a 2x2 matrix",
            "stability": "the smallest X,Y-invariant subspace containing Im(I) is V",
            "base_field_for_executable_fixtures": "Q embedded in C",
            "gauge_group": "GL(2)",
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
            "Exact rational fixture checks for dim(V)=2, dim(W)=1 only. "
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
