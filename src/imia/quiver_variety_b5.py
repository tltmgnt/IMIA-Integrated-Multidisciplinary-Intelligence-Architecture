"""Exact bounded Jordan-quiver checks for dim(V)=3, dim(W)=2 (B5).

The module validates supplied rational fixtures only; it does not construct
the geometric quotient or prove general Nakajima-variety theorems.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from typing import TypeAlias

ExactRational: TypeAlias = Fraction | int | str
Matrix3: TypeAlias = tuple[tuple[Fraction, Fraction, Fraction], ...]
FramingI: TypeAlias = tuple[tuple[Fraction, Fraction], ...]
FramingJ: TypeAlias = tuple[tuple[Fraction, Fraction, Fraction], ...]
Vector3 = tuple[Fraction, Fraction, Fraction]


def _q(value: ExactRational, name: str) -> Fraction:
    if isinstance(value, (bool, float)) or not isinstance(value, (int, Fraction, str)):
        raise TypeError(f"{name} must be an exact rational (int, Fraction, or str)")
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError(f"{name} is not a valid rational") from error


def _matrix(values: tuple[tuple[ExactRational, ...], ...], rows: int, cols: int, name: str):
    if len(values) != rows or any(len(row) != cols for row in values):
        raise ValueError(f"{name} must be a {rows}x{cols} matrix")
    return tuple(
        tuple(_q(values[r][c], f"{name}[{r}][{c}]") for c in range(cols))
        for r in range(rows)
    )


def _mm(a, b):
    inner = len(b)
    if not a or any(len(row) != inner for row in a):
        raise ValueError("incompatible matrix dimensions")
    cols = len(b[0])
    if any(len(row) != cols for row in b):
        raise ValueError("ragged matrix")
    return tuple(
        tuple(sum((a[r][k] * b[k][c] for k in range(inner)), Fraction(0)) for c in range(cols))
        for r in range(len(a))
    )


def _inverse(a: Matrix3) -> Matrix3:
    rows = [[*a[r], *(Fraction(int(r == c)) for c in range(3))] for r in range(3)]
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


def _columns(a) -> list[Vector3]:
    return [tuple(a[r][c] for r in range(3)) for c in range(len(a[0]))]


def _mv(a: Matrix3, v: Vector3) -> Vector3:
    return tuple(sum((a[r][c] * v[c] for c in range(3)), Fraction(0)) for r in range(3))  # type: ignore[return-value]


def _record(value: Fraction) -> dict[str, int]:
    return {"numerator": value.numerator, "denominator": value.denominator}


@dataclass(frozen=True)
class JordanQuiverB5:
    """Jordan-quiver data with dim(V)=3 and dim(W)=2; W is fixed."""

    x: tuple[tuple[ExactRational, ...], ...]
    y: tuple[tuple[ExactRational, ...], ...]
    i: tuple[tuple[ExactRational, ...], ...]
    j: tuple[tuple[ExactRational, ...], ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "x", _matrix(self.x, 3, 3, "x"))
        object.__setattr__(self, "y", _matrix(self.y, 3, 3, "y"))
        object.__setattr__(self, "i", _matrix(self.i, 3, 2, "i"))
        object.__setattr__(self, "j", _matrix(self.j, 2, 3, "j"))

    @property
    def moment_map(self) -> Matrix3:
        return tuple(
            tuple(
                _mm(self.x, self.y)[r][c] - _mm(self.y, self.x)[r][c]
                + _mm(self.i, self.j)[r][c]
                for c in range(3)
            )
            for r in range(3)
        )

    @property
    def moment_map_zero(self) -> bool:
        return all(value == 0 for row in self.moment_map for value in row)

    @property
    def generated_columns(self) -> tuple[Vector3, ...]:
        columns = _columns(self.i)
        while True:
            expanded = columns + [_mv(self.x, v) for v in columns] + [
                _mv(self.y, v) for v in columns
            ]
            if _rank(expanded) == _rank(columns):
                return tuple(columns)
            columns = expanded
            if _rank(columns) == 3:
                return tuple(columns)

    @property
    def stable(self) -> bool:
        return _rank(list(self.generated_columns)) == 3

    def gauge_transform(self, g: tuple[tuple[ExactRational, ...], ...]) -> JordanQuiverB5:
        matrix = _matrix(g, 3, 3, "g")
        inverse = _inverse(matrix)
        return JordanQuiverB5(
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


def run_jordan_quiver_b5(problem: JordanQuiverB5) -> dict[str, object]:
    moment = problem.moment_map
    moment_ok, stable = problem.moment_map_zero, problem.stable
    result: dict[str, object] = {
        "schema": "imia.quiver-variety.jordan-b5.v1",
        "benchmark_id": "QV-JORDAN-B5",
        "input": problem.evidence_input(),
        "convention": {
            "quiver": "one vertex, one loop (Jordan quiver)",
            "dimension_vectors": {"v": [3], "w": [2]},
            "maps": "X,Y are 3x3; I:W->V is 3x2; J:V->W is 2x3",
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
        "claim_state": "COMPUTATIONALLY_SUPPORTED" if moment_ok and stable else "REJECTED",
        "proof_status": "NOT_A_GENERAL_MATHEMATICAL_PROOF",
        "scope_limit": (
            "Exact rational fixture checks for dim(V)=3, dim(W)=2 only. "
            "No global quotient construction, smoothness theorem, or general "
            "Nakajima-variety result is established."
        ),
    }
    if moment_ok and stable:
        result["bounded_conclusion"] = (
            "This exact fixture satisfies the matrix moment-map equation and "
            "generated-by-framing stability; no global geometric identification is inferred."
        )
    canonical = json.dumps(
        result, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    result["artifact_sha256"] = sha256(canonical).hexdigest()
    return result
