"""Structural gap analysis, not a mathematical proof judgment."""
from dataclasses import dataclass
from .obligation_frontier import analyze_frontier
from .proof_obligations import Obligation


@dataclass(frozen=True)
class Gap:
    obligation: str
    direct_dependencies: tuple[str, ...]
    downstream: tuple[str, ...]


@dataclass(frozen=True)
class GapReport:
    root: str
    gaps: tuple[Gap, ...]
    proof_validity: str = "NOT_ASSESSED"


def analyze_gaps(items: list[Obligation], root: str) -> GapReport:
    """Rank reachable obligations by distinct downstream dependency impact.

    All registry obligations are treated as unresolved for this structural
    view. Evidence and review state are not interpreted as proof acceptance.
    """
    frontier = analyze_frontier(items, root)
    by_id = {item.id: item for item in items}
    ancestors = {}
    for layer in frontier.layers:
        for key in layer:
            deps = by_id[key].dependencies
            ancestors[key] = set(deps)
            for dep in deps:
                ancestors[key].update(ancestors[dep])
    gaps = []
    for key in frontier.reachable:
        downstream = tuple(sorted(k for k in frontier.reachable
                                  if key in ancestors[k]))
        gaps.append(Gap(key, tuple(sorted(set(by_id[key].dependencies))), downstream))
    gaps.sort(key=lambda g: (-len(g.downstream), g.obligation))
    return GapReport(root, tuple(gaps))
