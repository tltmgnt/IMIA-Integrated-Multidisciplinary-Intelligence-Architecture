"""Seeded, independently generated exact-rational B8 fixtures."""
from __future__ import annotations

import random
from fractions import Fraction


def generate_fixtures(seed: int, count: int = 32) -> list[dict[str, object]]:
    """Generate reproducible raw Jordan-quiver inputs with rational entries."""
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError("count must be an integer")
    if count < 1 or count > 512:
        raise ValueError("count must be between 1 and 512")
    rng = random.Random(seed)

    def rational() -> Fraction:
        return Fraction(rng.randint(-4, 4), rng.randint(1, 5))

    fixtures = []
    for index in range(count):
        n, w = 2 + index % 3, 1 + index % 2
        x = tuple(tuple(rational() for _ in range(n)) for _ in range(n))
        y = tuple(tuple(rational() for _ in range(n)) for _ in range(n))
        i = tuple(tuple(rational() for _ in range(w)) for _ in range(n))
        j = tuple(tuple(rational() for _ in range(n)) for _ in range(w))
        gauge = tuple(
            tuple(
                Fraction(rng.choice((-3, -2, -1, 1, 2, 3)))
                if row == col
                else rational() if row < col
                else Fraction(0)
                for col in range(n)
            )
            for row in range(n)
        )
        fixtures.append({
            "case_id": f"b8-seed-{seed}-case-{index:03d}",
            "seed": seed, "x": x, "y": y, "i": i, "j": j,
            "gauge": gauge,
        })
    return fixtures
