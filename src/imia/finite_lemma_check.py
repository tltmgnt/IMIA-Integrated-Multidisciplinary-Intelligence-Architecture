"""Finite-domain checks for explicitly supplied mathematical predicates.

A passing finite check is not a proof of an unbounded statement.
"""
from dataclasses import dataclass
from itertools import product
from typing import Callable


@dataclass(frozen=True)
class CheckResult:
    status: str
    checked: int
    applicable: int
    counterexample: tuple | None = None


def check_finite(domains, hypothesis: Callable, conclusion: Callable, *, limit=10000):
    """Check H(x) => C(x) in deterministic product order; propagate errors."""
    if limit < 1:
        raise ValueError("limit must be positive")
    domains = tuple(tuple(d) for d in domains)
    checked = applicable = 0
    for point in product(*domains):
        if checked == limit:
            return CheckResult("INCONCLUSIVE_LIMIT", checked, applicable)
        checked += 1
        if hypothesis(*point):
            applicable += 1
            if not conclusion(*point):
                return CheckResult("COUNTEREXAMPLE", checked, applicable, point)
    status = "NO_COUNTEREXAMPLE" if applicable else "VACUOUS"
    return CheckResult(status, checked, applicable)
