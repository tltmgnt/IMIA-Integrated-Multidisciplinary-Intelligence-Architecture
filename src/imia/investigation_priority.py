"""Read-only investigation scheduling based on structural gap impact."""
from dataclasses import dataclass
from math import isfinite
from .proof_gap import analyze_gaps
from .proof_obligations import Obligation


@dataclass(frozen=True)
class Estimate:
    readiness: float
    value: float
    cost: float

    def __post_init__(self):
        if not all(isfinite(x) for x in (self.readiness, self.value, self.cost)):
            raise ValueError("estimates must be finite")
        if not 0 <= self.readiness <= 1 or self.value < 0 or self.cost < 0:
            raise ValueError("invalid estimate")


@dataclass(frozen=True)
class Priority:
    obligation: str
    impact: int
    score: float


@dataclass(frozen=True)
class PriorityReport:
    root: str
    ranked: tuple[Priority, ...]
    unestimated: tuple[str, ...]
    proof_validity: str = "NOT_ASSESSED"


def rank_investigations(items: list[Obligation], root: str,
                        estimates: dict[str, Estimate],
                        epsilon: float = 1e-6) -> PriorityReport:
    """Rank only explicitly estimated reachable obligations; never promote state."""
    if not isfinite(epsilon) or epsilon <= 0:
        raise ValueError("epsilon must be positive and finite")
    report = analyze_gaps(items, root)
    reachable = {g.obligation for g in report.gaps}
    if set(estimates) - reachable:
        raise ValueError("estimate for unknown or unreachable obligation")
    ranked = []
    for gap in report.gaps:
        if gap.obligation not in estimates:
            continue
        e = estimates[gap.obligation]
        impact = len(gap.downstream)
        score = impact * e.readiness * e.value / (e.cost + epsilon)
        if not isfinite(score):
            raise ValueError("non-finite priority score")
        ranked.append(Priority(gap.obligation, impact, score))
    ranked.sort(key=lambda p: (-p.score, p.obligation))
    return PriorityReport(root, tuple(ranked), tuple(sorted(reachable - set(estimates))))
