"""Deterministic selection of caller-supplied research candidates."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Proposal:
    identifier: str
    cost: int
    information_gain: float
    feasibility: float


def select(proposals, budget):
    """Rank feasible proposals by estimated gain per cost, not proof quality."""
    if type(budget) is not int or budget < 0:
        raise ValueError("nonnegative integer budget required")
    ranked = []
    seen = set()
    for p in proposals:
        if not p.identifier or p.identifier in seen:
            raise ValueError("unique nonempty identifiers required")
        seen.add(p.identifier)
        if type(p.cost) is not int or p.cost <= 0:
            raise ValueError("positive integer cost required")
        if not isfinite(p.information_gain) or p.information_gain < 0:
            raise ValueError("finite nonnegative gain required")
        if not isfinite(p.feasibility) or not 0 <= p.feasibility <= 1:
            raise ValueError("feasibility must be in [0, 1]")
        if p.cost <= budget:
            ranked.append((p.information_gain * p.feasibility / p.cost, p))
    ranked.sort(key=lambda item: (-item[0], item[1].identifier))
    return [p for _, p in ranked]
