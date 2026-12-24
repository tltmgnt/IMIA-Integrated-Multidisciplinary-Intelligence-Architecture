"""Exact bounded Jordan-quiver checks for dim(V)=3, dim(W)=1 (B4).

This module checks exact rational fixtures only. It does not construct the
geometric quotient or prove a general theorem about Nakajima varieties.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from typing import TypeAlias

ExactRational: TypeAlias = Fraction | int | str
Vector3 = tuple[Fraction, Fraction, Fraction]
Matrix3 = tuple[tuple[Fraction, Fraction, Fraction], ...]


def _q(value: ExactRational, name: str) -> Fraction:
    if isinstance(value, (bool, float)) or not isinstance(value, (int, Fraction, str)):
        raise TypeError(f"{name} must be an exact rational (int, Fraction, or str)")
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError(f"{name} is not a valid rational") from error


def _matrix3(values: tuple[tuple[ExactRational, ...], ...], name: str) -> Matrix3:
    if len(values) != 3 or any(len(row) != 3 for row in values):
        raise ValueError(f"{name} must be a 3x3 matrix")
    return tuple(
        tuple(_q(values[r][c], f"{name}[{r}][{c}]") for c in range(3))
        for r in range(3)
    )


def _vector3(values: tuple[ExactRational, ...], name: str) -> Vector3:
    if len(values) != 3:
        raise ValueError(f"{name} must have length 3")
    return tuple(_q(value, f"{name}[{index}]") for index, value in enumerate(values))  # type: ignore[return-value]


def _mm(a: Matrix3, b: Matrix3) -> Matrix3:
    return tuple(
        tuple(sum((a[r][k] * b[k][c] for k in range(3)), Fraction(0)) for c in range(3))
        for r in range(3)
    )


def _mv(a: Matrix3, v: Vector3) -> Vector3:
    return tuple(sum((a[r][c] * v[c] for c in range(3)), Fraction(0)) for r in range(3))  # type: ignore[return-value]


def _row_times_matrix(v: Vector3, a: Matrix3) -> Vector3:
    return tuple(sum((v[r] * a[r][c] for r in range(3)), Fraction(0)) for c in range(3))  # type: ignore[return-value]


def _add(a: Matrix3, b: Matrix3, sign: int = 1) -> Matrix3:
    return tuple(tuple(a[r][c] + sign * b[r][c] for c in range(3)) for r in range(3))


def _inverse(a: Matrix3) -> Matrix3:
    rows = [
        [*a[r], *(Fraction(int(r == c)) for c in range(3))]
        for r in range(3)
    ]
    for col in range(3):
        pivot = next((r for r in range(col, 3) if rows[r][col] != 0), None)
        if pivot is None:
            raise ValueError("gauge matrix must be invertible")
        rows[col], rows[pivot] = rows[pivot], rows[col]
        scale = rows[col][col]
        rows[col] = [value / scale for value in rows[col]]
        for r in range(3):
            if r != col:
                factor = rows[r][col]
                rows[r] = [rows[r][c] - factor * rows[col][c] for c in range(6)]
    return tuple(tuple(rows[r][c] for c in range(3, 6)) for r in range(3))


def _rank(columns: list[Vector3]) -> int:
    if not columns:
        return 0
    rows = [[columns[c][r] for c in range(len(columns))] for r in range(3)]
    pivot_row = 0
    for col in range(len(columns)):
        pivot = next((r for r in range(pivot_row, 3) if rows[r][col] != 0), None)
        if pivot is None:
            continue
        rows[pivot_row], rows[pivot] = rows[pivot], rows[pivot_row]
        scale = rows[pivot_row][col]
        rows[pivot_row] = [value / scale for value in rows[pivot_row]]
        for r in range(3):
            if r != pivot_row:
                factor = rows[r][col]
                rows[r] = [rows[r][c] - factor * rows[pivot_row][c] for c in range(len(columns))]
        pivot_row += 1
        if pivot_row == 3:
            break
    return pivot_row


def _record(value: Fraction) -> dict[str, int]:
    return {"numerator": value.numerator, "denominator": value.denominator}


@dataclass(frozen=True)
class JordanQuiverB4:
    """A rational Jordan-quiver representation with dim(V)=3, dim(W)=1.

    X,Y are 3x3 endomorphisms; I is a column in V; J is a row in V*.
    The gauge group GL(V)=GL(3) acts trivially on the fixed framing W.
    """

    x: tuple[tuple[ExactRational, ...], ...]
    y: tuple[tuple[ExactRational, ...], ...]
    i: tuple[ExactRational, ...]
    j: tuple[ExactRational, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "x", _matrix3(self.x, "x"))
        object.__setattr__(self, "y", _matrix3(self.y, "y"))
        object.__setattr__(self, "i", _vector3(self.i, "i"))
        object.__setattr__(self, "j", _vector3(self.j, "j"))

    @property
    def moment_map(self) -> Matrix3:
        xy, yx = _mm(self.x, self.y), _mm(self.y, self.x)
        ij = tuple(tuple(self.i[r] * self.j[c] for c in range(3)) for r in range(3))
        return _add(_add(xy, yx, sign=-1), ij)

    @property
    def moment_map_zero(self) -> bool:
        return all(value == 0 for row in self.moment_map for value in row)

    @property
    def generated_columns(self) -> tuple[Vector3, ...]:
        """Compute the exact X,Y-invariant closure of Im(I) until stable."""
        columns: list[Vector3] = [self.i]
        while True:
            old_rank = _rank(columns)
            expanded = columns + [_mv(self.x, v) for v in columns] + [
                _mv(self.y, v) for v in columns
            ]
            new_rank = _rank(expanded)
            if new_rank == old_rank:
                return tuple(columns)
            columns = expanded
            if new_rank == 3:
                return tuple(columns)

    @property
    def stable(self) -> bool:
        return _rank(list(self.generated_columns)) == 3

    def gauge_transform(
        self, g: tuple[tuple[ExactRational, ...], ...]
    ) -> JordanQuiverB4:
        matrix = _matrix3(g, "g")
        inverse = _inverse(matrix)
        return JordanQuiverB4(
            x=_mm(_mm(matrix, self.x), inverse),
            y=_mm(_mm(matrix, self.y), inverse),
            i=_mv(matrix, self.i),
            j=_row_times_matrix(self.j, inverse),
        )

    def evidence_input(self) -> dict[str, object]:
        return {
            "x": [[_record(value) for value in row] for row in self.x],
            "y": [[_record(value) for value in row] for row in self.y],
            "i": [_record(value) for value in self.i],
            "j": [_record(value) for value in self.j],
        }


def run_jordan_quiver_b4(problem: JordanQuiverB4) -> dict[str, object]:
    """Run finite exact checks and emit a non-proof evidence record."""
    moment = problem.moment_map
    moment_ok = problem.moment_map_zero
    stable = problem.stable
    accepted = moment_ok and stable
    result: dict[str, object] = {
        "schema": "imia.quiver-variety.jordan-b4.v1",
        "benchmark_id": "QV-JORDAN-B4",
        "input": problem.evidence_input(),
        "convention": {
            "quiver": "one vertex, one loop (Jordan quiver)",
            "dimension_vectors": {"v": [3], "w": [1]},
            "maps": "X,Y are 3x3; I is 3x1; J is 1x3",
            "moment_map": "[X,Y] + I*J = 0 as a 3x3 matrix",
            "stability": "the smallest X,Y-invariant subspace containing Im(I) is V",
            "base_field_for_executable_fixtures": "Q embedded in C",
            "gauge_group": "GL(V)=GL(3); W is fixed",
        },
        "checks": {
            "exact_rational_inputs": True,
            "moment_map_zero": moment_ok,
            "moment_map_value": [[_record(value) for value in row] for row in moment],
            "generated_by_framing_stability": stable,
            "generated_subspace_rank": _rank(list(problem.generated_columns)),
            "gauge_action_defined": True,
        },
        "claim_state": "COMPUTATIONALLY_SUPPORTED" if accepted else "REJECTED",
        "proof_status": "NOT_A_GENERAL_MATHEMATICAL_PROOF",
        "scope_limit": (
            "Exact rational fixture checks for dim(V)=3, dim(W)=1 only. "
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
