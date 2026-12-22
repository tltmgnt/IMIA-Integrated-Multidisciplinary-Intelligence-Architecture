"""Read-only analysis of proposed proof decompositions.

Dependencies are proposed sub-obligations, not verified implications.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Decomposition:
    parent: str
    children: tuple[str, ...]
    assumptions: tuple[str, ...] = ()

    def __post_init__(self):
        if not self.parent or not self.children:
            raise ValueError("parent and children required")
        if len(set(self.children)) != len(self.children):
            raise ValueError("duplicate child")
        if any(not x for x in self.children + self.assumptions):
            raise ValueError("empty identifier")


@dataclass(frozen=True)
class Assessment:
    parent: str
    reachable: tuple[str, ...]
    unresolved_assumptions: tuple[str, ...]
    cycles: tuple[tuple[str, ...], ...]
    implication: str = "NOT_VERIFIED"


def assess(parent: str, proposals: tuple[Decomposition, ...],
           discharged: frozenset[str] = frozenset()) -> Assessment:
    """Inspect the reachable proposal graph without modifying any proof state."""
    if not parent:
        raise ValueError("parent required")
    graph = {}
    for p in proposals:
        if p.parent in graph:
            raise ValueError("multiple proposals for one parent")
        graph[p.parent] = p
    seen, active, cycles, assumptions = set(), [], set(), set()

    def visit(node):
        if node in active:
            cycles.add(tuple(active[active.index(node):] + [node]))
            return
        if node in seen:
            return
        seen.add(node)
        active.append(node)
        p = graph.get(node)
        if p:
            assumptions.update(a for a in p.assumptions if a not in discharged)
            for child in sorted(p.children):
                visit(child)
        active.pop()

    visit(parent)
    return Assessment(parent, tuple(sorted(seen - {parent})),
                      tuple(sorted(assumptions)), tuple(sorted(cycles)))
