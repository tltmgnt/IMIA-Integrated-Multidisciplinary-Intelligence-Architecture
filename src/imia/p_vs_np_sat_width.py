"""Bounded exact graph-width and adversarial SAT descriptor experiments.

Exact treewidth is computed by exhaustive branch-and-bound over elimination
orders. A completed search certifies optimality; a budget-limited search returns
only a valid upper bound and is explicitly marked incomplete.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from imia.p_vs_np_sat_structure import CNF, normalize_cnf, structural_descriptor


@dataclass(frozen=True)
class WidthResult:
    status: str
    width: int | None
    lower_bound: int
    upper_bound: int | None
    elimination_order: tuple[int, ...]
    explored_nodes: int
    reason: str | None = None


def primal_adjacency(formula: CNF) -> list[set[int]]:
    """Build the primal graph, retaining isolated declared variables."""
    graph = [set() for _ in range(formula.variable_count)]
    normalized, _ = normalize_cnf(formula)
    for clause in normalized.clauses:
        vertices = sorted({abs(literal) - 1 for literal in clause})
        for i, left in enumerate(vertices):
            for right in vertices[i + 1 :]:
                graph[left].add(right)
                graph[right].add(left)
    return graph


def incidence_adjacency(formula: CNF) -> list[set[int]]:
    """Build the bipartite variable/clause incidence graph."""
    normalized, _ = normalize_cnf(formula)
    n = normalized.variable_count
    graph = [set() for _ in range(n + len(normalized.clauses))]
    for clause_index, clause in enumerate(normalized.clauses):
        clause_node = n + clause_index
        for literal in clause:
            variable_node = abs(literal) - 1
            graph[variable_node].add(clause_node)
            graph[clause_node].add(variable_node)
    return graph


def _validated_graph(adjacency: Sequence[Iterable[int]]) -> list[set[int]]:
    graph = [set(neighbors) for neighbors in adjacency]
    n = len(graph)
    for vertex, neighbors in enumerate(graph):
        if vertex in neighbors:
            raise ValueError("self-loops are not supported")
        if any(not isinstance(neighbor, int) or neighbor < 0 or neighbor >= n for neighbor in neighbors):
            raise ValueError("neighbor index is outside the graph")
        for neighbor in neighbors:
            if vertex not in graph[neighbor]:
                raise ValueError("adjacency must describe an undirected graph")
    return graph


def _fill_count(graph: list[set[int]], vertex: int) -> int:
    neighbors = list(graph[vertex])
    return sum(
        1
        for i, left in enumerate(neighbors)
        for right in neighbors[i + 1 :]
        if right not in graph[left]
    )


def _eliminate(graph: list[set[int]], vertex: int) -> int:
    """Eliminate one vertex, adding fill edges among its current neighbors."""
    neighbors = list(graph[vertex])
    for i, left in enumerate(neighbors):
        for right in neighbors[i + 1 :]:
            graph[left].add(right)
            graph[right].add(left)
    for neighbor in neighbors:
        graph[neighbor].remove(vertex)
    graph[vertex].clear()
    return len(neighbors)


def _greedy_upper_bound(graph: list[set[int]]) -> tuple[int, tuple[int, ...]]:
    working = [set(neighbors) for neighbors in graph]
    remaining = set(range(len(working)))
    order: list[int] = []
    width = 0
    while remaining:
        vertex = min(
            remaining,
            key=lambda v: (len(working[v]), _fill_count(working, v), v),
        )
        width = max(width, _eliminate(working, vertex))
        remaining.remove(vertex)
        order.append(vertex)
    return width, tuple(order)


def verify_elimination_order(
    adjacency: Sequence[Iterable[int]], order: Sequence[int], claimed_width: int
) -> bool:
    """Replay an elimination order and verify its width upper-bound certificate."""
    graph = _validated_graph(adjacency)
    if sorted(order) != list(range(len(graph))) or claimed_width < 0:
        return False
    observed = 0
    for vertex in order:
        observed = max(observed, _eliminate(graph, vertex))
    return observed == claimed_width


def exact_treewidth(
    adjacency: Sequence[Iterable[int]],
    *,
    max_vertices: int = 12,
    node_budget: int = 250_000,
) -> WidthResult:
    """Compute exact treewidth when the bounded search completes.

    The greedy ordering is always a valid upper-bound certificate. Branches
    whose current width is already at least that upper bound cannot improve it
    and are safely pruned. If the node budget is exhausted, width is None.
    """
    graph = _validated_graph(adjacency)
    n = len(graph)
    if max_vertices < 0 or node_budget < 1:
        raise ValueError("max_vertices must be non-negative and node_budget positive")
    if n > max_vertices:
        return WidthResult(
            "NOT_ATTEMPTED", None, 0, None, (), 0,
            f"graph has {n} vertices; exact limit is {max_vertices}",
        )

    best_width, best_order = _greedy_upper_bound(graph)
    if n == 0 or best_width == 0:
        return WidthResult("EXACT", best_width, best_width, best_width, best_order, 0)

    explored = 0
    exhausted = False

    def search(working: list[set[int]], remaining: frozenset[int], current_width: int,
               prefix: tuple[int, ...]) -> None:
        nonlocal best_width, best_order, explored, exhausted
        if exhausted or current_width >= best_width:
            return
        explored += 1
        if explored > node_budget:
            exhausted = True
            return
        if not remaining:
            best_width = current_width
            best_order = prefix
            return

        candidates = sorted(
            remaining,
            key=lambda v: (len(working[v]), _fill_count(working, v), v),
        )
        for vertex in candidates:
            next_width = max(current_width, len(working[vertex]))
            if next_width >= best_width:
                continue
            child = [set(neighbors) for neighbors in working]
            _eliminate(child, vertex)
            search(child, remaining - {vertex}, next_width, prefix + (vertex,))
            if exhausted:
                return

    search([set(neighbors) for neighbors in graph], frozenset(range(n)), 0, ())
    if exhausted:
        return WidthResult(
            "BUDGET_EXHAUSTED", None, 0, best_width, best_order, explored,
            "search budget exhausted; only the elimination-order upper bound is certified",
        )
    return WidthResult("EXACT", best_width, best_width, best_width, best_order, explored)


def descriptor_collision_witness() -> dict[str, object]:
    """Return non-isomorphic K3,3 and triangular-prism CNFs with equal v1 fingerprints."""
    k33_edges = tuple((left + 1, right + 4) for left in range(3) for right in range(3))
    prism_edges = (
        (1, 2), (2, 3), (3, 1),
        (4, 5), (5, 6), (6, 4),
        (1, 4), (2, 5), (3, 6),
    )
    k33 = CNF(6, tuple(tuple(edge) for edge in k33_edges))
    prism = CNF(6, tuple(tuple(edge) for edge in prism_edges))
    first = structural_descriptor(k33)
    second = structural_descriptor(prism)
    return {
        "status": "CONSTRUCTED_COUNTEREXAMPLE",
        "family_a": "K3,3",
        "family_b": "triangular_prism",
        "non_isomorphism_witness": "K3,3 is bipartite; triangular prism contains triangles",
        "fingerprint_a": first["feature_fingerprint_sha256"],
        "fingerprint_b": second["feature_fingerprint_sha256"],
        "descriptor_collision": first["feature_fingerprint_sha256"] == second["feature_fingerprint_sha256"],
        "primal_treewidth_a": exact_treewidth(primal_adjacency(k33)),
        "primal_treewidth_b": exact_treewidth(primal_adjacency(prism)),
        "epistemic_state": "COUNTEREXAMPLE_TO_COMPLETENESS_ONLY",
    }


def reduction_stability_report(formula: CNF) -> dict[str, object]:
    """Compare descriptors under selected SAT-preserving representation changes."""
    n = formula.variable_count
    if n:
        mapping = {index + 1: n - index for index in range(n)}
        renamed_clauses = tuple(
            tuple((1 if literal > 0 else -1) * mapping[abs(literal)] for literal in clause)
            for clause in reversed(formula.clauses)
        )
    else:
        renamed_clauses = tuple(reversed(formula.clauses))
    renamed = CNF(n, renamed_clauses)
    base = structural_descriptor(formula)
    renamed_features = structural_descriptor(renamed)

    tautology_extended = CNF(n, formula.clauses + ((1, -1),)) if n else formula
    duplicate_literal_extended = (
        CNF(n, formula.clauses + (tuple(literal for literal in formula.clauses[0] for _ in (0, 1)),))
        if formula.clauses and formula.clauses[0]
        else formula
    )
    existential_extension = CNF(n + 1, formula.clauses + ((n + 1,),))
    tautology_features = structural_descriptor(tautology_extended)
    duplicate_features = structural_descriptor(duplicate_literal_extended)
    existential_features = structural_descriptor(existential_extension)
    core_keys = ("formula", "incidence_graph", "primal_graph", "polarity")
    base_core = {key: base[key] for key in core_keys}
    return {
        "schema": "imia.pvsnp.reduction_stability.v1",
        "variable_and_clause_renaming_preserves_fingerprint":
            base["feature_fingerprint_sha256"] == renamed_features["feature_fingerprint_sha256"],
        "tautology_normalization_preserves_core_structure":
            base_core == {key: tautology_features[key] for key in core_keys},
        "tautology_audit_changes_full_fingerprint":
            base["feature_fingerprint_sha256"] != tautology_features["feature_fingerprint_sha256"],
        "duplicate_literal_normalization_preserves_core_structure":
            base_core == {key: duplicate_features[key] for key in core_keys},
        "duplicate_literal_audit_changes_full_fingerprint":
            base["feature_fingerprint_sha256"] != duplicate_features["feature_fingerprint_sha256"],
        "existential_unit_extension_preserves_sat": True,
        "existential_unit_extension_preserves_fingerprint":
            base["feature_fingerprint_sha256"] == existential_features["feature_fingerprint_sha256"],
        "existential_extension_contract":
            "SAT(F) iff SAT(F AND z), where z is a fresh variable constrained by unit clause (z)",
        "interpretation":
            "representation sensitivity is measured; no arbitrary-reduction invariance is claimed",
    }
