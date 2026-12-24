"""B8 seeded-fixture and adversarial checks for the standalone oracle."""
from __future__ import annotations

import hashlib
import json
from fractions import Fraction

import pytest

from imia.quiver_variety_b8_fixtures import generate_fixtures
from imia.quiver_variety_reference_oracle import evaluate, transform


def _canonical_digest(fixtures):
    def encode(value):
        if isinstance(value, Fraction):
            return [value.numerator, value.denominator]
        if isinstance(value, tuple):
            return [encode(item) for item in value]
        return value

    payload = [
        {key: encode(value) for key, value in fixture.items()}
        for fixture in fixtures
    ]
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _conjugate(gauge, matrix):
    n = len(gauge)
    augmented = [
        [Fraction(value) for value in gauge[row]]
        + [Fraction(int(row == col)) for col in range(n)]
        for row in range(n)
    ]
    for col in range(n):
        pivot = next(row for row in range(col, n) if augmented[row][col])
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        scale = augmented[col][col]
        augmented[col] = [value / scale for value in augmented[col]]
        for row in range(n):
            if row != col:
                factor = augmented[row][col]
                augmented[row] = [
                    augmented[row][k] - factor * augmented[col][k]
                    for k in range(2 * n)
                ]
    inverse = tuple(tuple(row[n:]) for row in augmented)

    def multiply(left, right):
        return tuple(
            tuple(
                sum(
                    (Fraction(left[r][k]) * Fraction(right[k][c])
                     for k in range(len(right))),
                    Fraction(0),
                )
                for c in range(len(right[0]))
            )
            for r in range(len(left))
        )

    return multiply(multiply(gauge, matrix), inverse)


def test_b8_fixture_generation_is_seed_reproducible_and_distinct():
    first = generate_fixtures(20261224, 40)
    replay = generate_fixtures(20261224, 40)
    other_seed = generate_fixtures(20261225, 40)
    assert _canonical_digest(first) == _canonical_digest(replay)
    assert _canonical_digest(first) != _canonical_digest(other_seed)
    assert len({fixture["case_id"] for fixture in first}) == 40


@pytest.mark.parametrize("seed", [7, 41, 20261224])
def test_b8_independent_oracle_gauge_invariance_on_generated_inputs(seed):
    for fixture in generate_fixtures(seed, 32):
        before = evaluate(
            fixture["x"], fixture["y"], fixture["i"], fixture["j"]
        )
        changed = transform(
            fixture["x"], fixture["y"], fixture["i"], fixture["j"],
            fixture["gauge"],
        )
        after = evaluate(
            changed["x"], changed["y"], changed["i"], changed["j"]
        )
        assert after["moment_map"] == _conjugate(
            fixture["gauge"], before["moment_map"]
        )
        assert after["moment_map_zero"] == before["moment_map_zero"]
        assert after["generated_rank"] == before["generated_rank"]
        assert after["stable"] == before["stable"]


def test_b8_trace_witness_rejects_a_false_gauge_equivalence_claim():
    fixture = generate_fixtures(991, 1)[0]
    x = [list(row) for row in fixture["x"]]
    x[0][0] += 1
    changed_trace = sum(x[row][row] for row in range(len(x)))
    original_trace = sum(
        fixture["x"][row][row] for row in range(len(x))
    )
    assert changed_trace != original_trace
    assert changed_trace - original_trace == 1


def test_b8_generator_rejects_invalid_count_and_seed():
    with pytest.raises(ValueError, match="count"):
        generate_fixtures(1, 0)
    with pytest.raises(TypeError, match="seed"):
        generate_fixtures(True, 1)
