"""Recursive Topological Gap Analysis (TGA-Ω∞).

This module compares explicit current and target graph states, reports structural
and declared evidence gaps, and recursively decomposes supplied gap definitions.
It does not infer causality, mathematical truth, semantic equivalence, or proof.
All graph invariants are computed on the undirected projection of the supplied
simple graph and are diagnostic descriptors, not universal scientific metrics.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Mapping


@dataclass(frozen=True)
class TopologyState:
    """A caller-supplied, versionable representation of a system state."""

    nodes: tuple[str, ...] = ()
    edges: tuple[tuple[str, str], ...] = ()
    constraints: Mapping[str, str] = field(default_factory=dict)
    evidence: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if len(set(self.nodes)) != len(self.nodes):
            raise ValueError("node identifiers must be unique")
        if any(not isinstance(node, str) or not node.strip() for node in self.nodes):
            raise ValueError("node identifiers must be nonempty strings")
        node_set = set(self.nodes)
        normalized_edges = set()
        for edge in self.edges:
            if not isinstance(edge, tuple) or len(edge) != 2:
                raise ValueError("each edge must be a (source, target) tuple")
            source, target = edge
            if source not in node_set or target not in node_set:
                raise ValueError(f"edge endpoint is not registered: {edge}")
            if source == target:
                raise ValueError("self-loops are not supported")
            key = tuple(sorted((source, target)))
            if key in normalized_edges:
                raise ValueError(f"duplicate undirected edge: {edge}")
            normalized_edges.add(key)
        for name, values in (("constraints", self.constraints), ("evidence", self.evidence)):
            if not isinstance(values, Mapping):
                raise TypeError(f"{name} must be a mapping")
            if any(not isinstance(k, str) or not k.strip() for k in values):
                raise ValueError(f"{name} keys must be nonempty strings")
            if any(not isinstance(v, str) for v in values.values()):
                raise TypeError(f"{name} values must be strings")


@dataclass(frozen=True)
class GapDefinition:
    """A recursively decomposable gap; children must be explicitly supplied."""

    gap_id: str
    label: str
    current: TopologyState
    target: TopologyState
    children: tuple[GapDefinition, ...] = ()


def _graph_invariants(state: TopologyState) -> dict[str, int]:
    """Return component count and cycle rank for the undirected simple graph."""
    adjacency = {node: set() for node in state.nodes}
    for source, target in state.edges:
        adjacency[source].add(target)
        adjacency[target].add(source)
    unseen = set(state.nodes)
    components = 0
    while unseen:
        components += 1
        stack = [min(unseen)]
        unseen.remove(stack[0])
        while stack:
            current = stack.pop()
            for neighbor in sorted(adjacency[current] & unseen):
                unseen.remove(neighbor)
                stack.append(neighbor)
    cycle_rank = len(state.edges) - len(state.nodes) + components
    return {
        "node_count": len(state.nodes),
        "edge_count": len(state.edges),
        "component_count": components,
        "cycle_rank": cycle_rank,
    }


def compare_topologies(current: TopologyState, target: TopologyState) -> dict:
    """Compare explicit graph structure and declared constraint/evidence targets.

    Target evidence entries are interpreted as required status labels supplied
    by the caller (for example, VERIFIED). This function does not authenticate
    or validate the underlying evidence.
    """
    current_nodes, target_nodes = set(current.nodes), set(target.nodes)
    current_edges = {tuple(sorted(edge)) for edge in current.edges}
    target_edges = {tuple(sorted(edge)) for edge in target.edges}
    missing_nodes = sorted(target_nodes - current_nodes)
    extra_nodes = sorted(current_nodes - target_nodes)
    missing_edges = sorted(target_edges - current_edges)
    extra_edges = sorted(current_edges - target_edges)

    constraint_mismatches = {
        key: {"current": current.constraints.get(key), "target": value}
        for key, value in sorted(target.constraints.items())
        if current.constraints.get(key) != value
    }
    evidence_gaps = {
        key: {"current": current.evidence.get(key), "required": value}
        for key, value in sorted(target.evidence.items())
        if current.evidence.get(key) != value
    }
    current_invariants = _graph_invariants(current)
    target_invariants = _graph_invariants(target)
    invariant_deltas = {
        key: target_invariants[key] - current_invariants[key]
        for key in target_invariants
        if target_invariants[key] != current_invariants[key]
    }

    gaps = {
        "missing_nodes": missing_nodes,
        "extra_nodes": extra_nodes,
        "missing_edges": [list(edge) for edge in missing_edges],
        "extra_edges": [list(edge) for edge in extra_edges],
        "constraint_mismatches": constraint_mismatches,
        "evidence_gaps": evidence_gaps,
        "invariant_deltas": invariant_deltas,
    }
    gap_count = (
        len(missing_nodes) + len(extra_nodes) + len(missing_edges) + len(extra_edges)
        + len(constraint_mismatches) + len(evidence_gaps) + len(invariant_deltas)
    )
    return {
        "schema": "imia.tga.topology-comparison.v1",
        "status": "NO_DECLARED_GAPS" if gap_count == 0 else "GAPS_IDENTIFIED",
        "gap_count": gap_count,
        "gaps": gaps,
        "current_invariants": current_invariants,
        "target_invariants": target_invariants,
        "interpretation": (
            "Explicit structural comparison only; graph invariants are descriptive. "
            "No causal, semantic, scientific, or proof conclusion is established."
        ),
    }


class RecursiveTGAAnalyzer:
    """Analyze a supplied gap hierarchy with explicit depth and work budgets."""

    def __init__(self, max_depth: int = 8, max_nodes: int = 256):
        if not isinstance(max_depth, int) or max_depth < 0:
            raise ValueError("max_depth must be a nonnegative integer")
        if not isinstance(max_nodes, int) or max_nodes < 1:
            raise ValueError("max_nodes must be a positive integer")
        self.max_depth = max_depth
        self.max_nodes = max_nodes

    def analyze(self, root: GapDefinition) -> dict:
        if not isinstance(root, GapDefinition):
            raise TypeError("root must be a GapDefinition")
        visited = 0
        truncated = False
        active: set[str] = set()
        identifiers: set[str] = set()

        def visit(node: GapDefinition, depth: int) -> dict:
            nonlocal visited, truncated
            if not isinstance(node.gap_id, str) or not node.gap_id.strip():
                raise ValueError("gap_id must be a nonempty string")
            if not isinstance(node.label, str) or not node.label.strip():
                raise ValueError("gap label must be a nonempty string")
            if node.gap_id in active:
                truncated = True
                return {
                    "gap_id": node.gap_id,
                    "status": "CYCLE_DETECTED",
                    "children": [],
                }
            if node.gap_id in identifiers:
                raise ValueError(f"duplicate gap_id in hierarchy: {node.gap_id}")
            if depth > self.max_depth:
                truncated = True
                return {
                    "gap_id": node.gap_id,
                    "status": "DEPTH_LIMIT",
                    "children": [],
                }
            if visited >= self.max_nodes:
                truncated = True
                return {
                    "gap_id": node.gap_id,
                    "status": "NODE_BUDGET_EXHAUSTED",
                    "children": [],
                }

            identifiers.add(node.gap_id)
            active.add(node.gap_id)
            visited += 1
            comparison = compare_topologies(node.current, node.target)
            children = [visit(child, depth + 1) for child in node.children]
            active.remove(node.gap_id)
            child_incomplete = any(
                child.get("status") in {
                    "CYCLE_DETECTED", "DEPTH_LIMIT", "NODE_BUDGET_EXHAUSTED"
                } or child.get("analysis_status") == "INCOMPLETE"
                for child in children
            )
            return {
                "gap_id": node.gap_id,
                "label": node.label,
                "depth": depth,
                "analysis_status": "INCOMPLETE" if child_incomplete else "ANALYZED",
                "comparison": comparison,
                "children": children,
            }

        result = visit(root, 0)
        return {
            "schema": "imia.tga.recursive-analysis.v1",
            "analysis_status": "INCOMPLETE" if truncated else "ANALYZED",
            "visited_nodes": visited,
            "max_depth": self.max_depth,
            "max_nodes": self.max_nodes,
            "truncated": truncated,
            "root": result,
            "assurance": {
                "causality": "NOT_ASSESSED",
                "evidence_authenticity": "NOT_ASSESSED",
                "scientific_validity": "NOT_ASSESSED",
                "formal_proof": "NOT_ASSESSED",
                "human_review": "NOT_PERFORMED",
                "claim_promotion": "NOT_AUTHORIZED",
            },
            "limitations": [
                "Only caller-supplied nodes, edges, constraints, evidence labels, and child gaps are analyzed.",
                "Graph component count and cycle rank use the undirected projection.",
                "A structural match does not establish causal correctness or semantic equivalence.",
                "A bounded recursive analysis may be incomplete when a limit is reached.",
                "No evidence is authenticated and no theorem is proved or accepted.",
            ],
        }


def analyze_recursive_gap(root: GapDefinition, max_depth: int = 8, max_nodes: int = 256) -> dict:
    """Convenience entry point for bounded recursive TGA."""
    return RecursiveTGAAnalyzer(max_depth=max_depth, max_nodes=max_nodes).analyze(root)
