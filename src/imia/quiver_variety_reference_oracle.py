"""Independent exact-rational reference oracle for bounded Jordan-quiver data.

This module deliberately has no imports from the B2-B6 production benchmarks.
It operates on raw matrices and independently computes the moment map,
generated-by-framing span, and GL(V) action. It is a finite-fixture oracle,
not a quotient constructor or general geometric proof.
"""
from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

Q = Fraction
Matrix = tuple[tuple[Q, ...], ...]


def _exact_matrix(values: Sequence[Sequence[object]], name: str) -> Matrix:
    if not values or not values[0]:
        raise ValueError(f"{name} must be non-empty")
    width = len(values[0])
    if any(len(row) != width for row in values):
        raise ValueError(f"{name} must be rectangular")
    rows = []
    for r, row in enumerate(values):
        converted = []
        for c, value in enumerate(row):
            if isinstance(value, (bool, float)) or not isinstance(value, (int, Q, str)):
                raise TypeError(f"{name}[{r}][{c}] must be an exact rational")
            try:
                converted.append(Q(value))
            except (ValueError, ZeroDivisionError) as error:
                raise ValueError(f"{name}[{r}][{c}] is not rational") from error
        rows.append(tuple(converted))
    return tuple(rows)


def _multiply(a: Matrix, b: Matrix) -> Matrix:
    if len(a[0]) != len(b):
        raise ValueError("incompatible matrix dimensions")
    return tuple(
        tuple(
            sum((a[r][k] * b[k][c] for k in range(len(b))), Q(0))
            for c in range(len(b[0]))
        )
        for r in range(len(a))
    )


def _subtract(a: Matrix, b: Matrix) -> Matrix:
    if len(a) != len(b) or len(a[0]) != len(b[0]):
        raise ValueError("incompatible matrix dimensions")
    return tuple(
        tuple(a[r][c] - b[r][c] for c in range(len(a[0])))
        for r in range(len(a))
    )


def _rank(columns: Sequence[tuple[Q, ...]], dimension: int) -> int:
    if not columns:
        return 0
    work = [
        [columns[c][r] for c in range(len(columns))]
        for r in range(dimension)
    ]
    pivot_row = 0
    for col in range(len(columns)):
        pivot = next(
            (r for r in range(pivot_row, dimension) if work[r][col] != 0),
            None,
        )
        if pivot is None:
            continue
        work[pivot_row], work[pivot] = work[pivot], work[pivot_row]
        pivot_value = work[pivot_row][col]
        work[pivot_row] = [v / pivot_value for v in work[pivot_row]]
        for r in range(dimension):
            if r == pivot_row:
                continue
            multiplier = work[r][col]
            work[r] = [
                work[r][k] - multiplier * work[pivot_row][k]
                for k in range(len(columns))
            ]
        pivot_row += 1
        if pivot_row == dimension:
            break
    return pivot_row


def _independent_basis(vectors: Sequence[tuple[Q, ...]], dimension: int):
    basis: list[tuple[Q, ...]] = []
    current_rank = 0
    for vector in vectors:
        candidate_rank = _rank([*basis, vector], dimension)
        if candidate_rank > current_rank:
            basis.append(vector)
            current_rank = candidate_rank
        if current_rank == dimension:
            break
    return basis


def _inverse(a: Matrix) -> Matrix:
    n = len(a)
    if any(len(row) != n for row in a):
        raise ValueError("gauge matrix must be square")
    work = [
        [*a[r], *(Q(int(r == c)) for c in range(n))]
        for r in range(n)
    ]
    for col in range(n):
        pivot = next((r for r in range(col, n) if work[r][col]), None)
        if pivot is None:
            raise ValueError("gauge matrix must be invertible")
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


def evaluate(x, y, i, j) -> dict[str, object]:
    """Compute the full moment map and framing-generated span from raw data."""
    x, y = _exact_matrix(x, "x"), _exact_matrix(y, "y")
    i, j = _exact_matrix(i, "i"), _exact_matrix(j, "j")
    n = len(x)
    if len(x[0]) != n or len(y) != n or len(y[0]) != n:
        raise ValueError("x and y must be square matrices of equal size")
    if len(i) != n or len(j[0]) != n or len(i[0]) != len(j):
        raise ValueError("framing maps must have shapes n-by-w and w-by-n")

    xy, yx = _multiply(x, y), _multiply(y, x)
    ij = _multiply(i, j)
    moment = tuple(
        tuple(xy[r][c] - yx[r][c] + ij[r][c] for c in range(n))
        for r in range(n)
    )

    initial_vectors = [
        tuple(i[r][c] for r in range(n))
        for c in range(len(i[0]))
    ]
    basis = _independent_basis(initial_vectors, n)
    while True:
        images = []
        for vector in basis:
            column = tuple((value,) for value in vector)
            images.extend((
                tuple(row[0] for row in _multiply(x, column)),
                tuple(row[0] for row in _multiply(y, column)),
            ))
        expanded = _independent_basis([*basis, *images], n)
        if len(expanded) == len(basis):
            break
        basis = expanded
    return {
        "moment_map": moment,
        "moment_map_zero": all(
            value == 0 for row in moment for value in row
        ),
        "generated_rank": len(basis),
        "stable": len(basis) == n,
    }


def transform(x, y, i, j, gauge) -> dict[str, Matrix]:
    """Independently apply (GXG^-1, GYG^-1, GI, JG^-1)."""
    x, y = _exact_matrix(x, "x"), _exact_matrix(y, "y")
    i, j = _exact_matrix(i, "i"), _exact_matrix(j, "j")
    gauge = _exact_matrix(gauge, "gauge")
    n = len(x)
    if len(gauge) != n or len(gauge[0]) != n:
        raise ValueError("gauge must be n-by-n")
    inverse = _inverse(gauge)
    return {
        "x": _multiply(_multiply(gauge, x), inverse),
        "y": _multiply(_multiply(gauge, y), inverse),
        "i": _multiply(gauge, i),
        "j": _multiply(j, inverse),
    }
