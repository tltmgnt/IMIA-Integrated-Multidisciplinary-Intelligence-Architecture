"""Exploratory, representation-aware structural descriptors for DIMACS CNF.

This module is deliberately not a SAT solver and does not infer satisfiability,
complexity lower bounds, or P versus NP consequences.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


class DimacsError(ValueError):
    """Raised when a DIMACS CNF input violates the accepted grammar."""


@dataclass(frozen=True)
class CNF:
    """A DIMACS CNF formula with an explicit variable universe."""

    variable_count: int
    clauses: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        if self.variable_count < 0:
            raise ValueError("variable_count must be non-negative")
        for clause in self.clauses:
            for literal in clause:
                if literal == 0 or abs(literal) > self.variable_count:
                    raise ValueError(f"literal {literal} is outside the declared universe")

    @classmethod
    def from_dimacs(cls, source: str) -> "CNF":
        """Parse strict DIMACS CNF; clauses may span lines and empty clauses are valid."""
        header: tuple[int, int] | None = None
        tokens: list[int] = []
        for line_number, raw_line in enumerate(source.splitlines(), start=1):
            line = raw_line.strip()
            if not line or line.startswith("c"):
                continue
            parts = line.split()
            if parts[0] == "p":
                if header is not None or len(parts) != 4 or parts[1] != "cnf":
                    raise DimacsError(f"line {line_number}: malformed or repeated DIMACS header")
                try:
                    variables, clauses = int(parts[2]), int(parts[3])
                except ValueError as exc:
                    raise DimacsError(f"line {line_number}: non-integer header count") from exc
                if variables < 0 or clauses < 0:
                    raise DimacsError(f"line {line_number}: negative header count")
                header = (variables, clauses)
                continue
            if header is None:
                raise DimacsError(f"line {line_number}: clause data precedes header")
            try:
                tokens.extend(int(part) for part in parts)
            except ValueError as exc:
                raise DimacsError(f"line {line_number}: non-integer literal") from exc

        if header is None:
            raise DimacsError("missing 'p cnf' header")
        variable_count, declared_clause_count = header
        parsed: list[tuple[int, ...]] = []
        current: list[int] = []
        for literal in tokens:
            if literal == 0:
                parsed.append(tuple(current))
                current = []
            else:
                if abs(literal) > variable_count:
                    raise DimacsError(f"literal {literal} exceeds declared variable count")
                current.append(literal)
        if current:
            raise DimacsError("last clause is not terminated by 0")
        if len(parsed) != declared_clause_count:
            raise DimacsError(
                f"declared {declared_clause_count} clauses but parsed {len(parsed)}"
            )
        return cls(variable_count, tuple(parsed))


@dataclass(frozen=True)
class NormalizationAudit:
    duplicate_literals_removed: int
    tautological_clauses_removed: int
    duplicate_clauses_removed: int


def normalize_cnf(formula: CNF) -> tuple[CNF, NormalizationAudit]:
    """Remove duplicate literals/clauses and tautologies; preserve satisfiability."""
    normalized: set[tuple[int, ...]] = set()
    duplicate_literals = 0
    tautologies = 0
    duplicate_clauses = 0
    for raw_clause in formula.clauses:
        unique = set(raw_clause)
        duplicate_literals += len(raw_clause) - len(unique)
        if any(-literal in unique for literal in unique):
            tautologies += 1
            continue
        clause = tuple(sorted(unique, key=lambda value: (abs(value), value < 0)))
        if clause in normalized:
            duplicate_clauses += 1
        normalized.add(clause)
    ordered = tuple(sorted(normalized))
    return (
        CNF(formula.variable_count, ordered),
        NormalizationAudit(duplicate_literals, tautologies, duplicate_clauses),
    )


def _components(adjacency: list[set[int]]) -> int:
    seen: set[int] = set()
    count = 0
    for start in range(len(adjacency)):
        if start in seen:
            continue
        count += 1
        queue = deque([start])
        seen.add(start)
        while queue:
            node = queue.popleft()
            for neighbor in adjacency[node]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    queue.append(neighbor)
    return count


def _degree_histogram(adjacency: list[set[int]]) -> dict[str, int]:
    return {str(degree): count for degree, count in sorted(Counter(map(len, adjacency)).items())}


def structural_descriptor(formula: CNF) -> dict[str, object]:
    """Return deterministic baseline features invariant under variable/clause renaming.

    This is a lossy descriptor, not a complete graph-isomorphism invariant. The
    fingerprint identifies this feature vector only; collisions are expected.
    """
    normalized, audit = normalize_cnf(formula)
    n = normalized.variable_count
    clauses = normalized.clauses
    m = len(clauses)
    literal_count = sum(map(len, clauses))
    width_histogram = Counter(map(len, clauses))

    # Incidence graph: variable nodes [0,n), clause nodes [n,n+m).
    incidence = [set() for _ in range(n + m)]
    variable_positive = [0] * n
    variable_negative = [0] * n
    for clause_index, clause in enumerate(clauses):
        clause_node = n + clause_index
        for literal in clause:
            variable = abs(literal) - 1
            incidence[variable].add(clause_node)
            incidence[clause_node].add(variable)
            if literal > 0:
                variable_positive[variable] += 1
            else:
                variable_negative[variable] += 1

    # Primal graph: variables are adjacent when they share a clause.
    primal = [set() for _ in range(n)]
    for clause in clauses:
        variables = sorted({abs(literal) - 1 for literal in clause})
        for index, left in enumerate(variables):
            for right in variables[index + 1 :]:
                primal[left].add(right)
                primal[right].add(left)

    incidence_edges = sum(map(len, incidence)) // 2
    incidence_components = _components(incidence)
    primal_edges = sum(map(len, primal)) // 2
    polarity_profile = sorted(zip(variable_positive, variable_negative))

    features: dict[str, object] = {
        "schema": "imia.pvsnp.sat_structural_descriptor.v1",
        "epistemic_state": "EXPLORATORY_ONLY",
        "formula": {
            "variables": n,
            "normalized_clauses": m,
            "literals": literal_count,
            "clause_width_histogram": {
                str(width): count for width, count in sorted(width_histogram.items())
            },
        },
        "incidence_graph": {
            "vertices": n + m,
            "edges": incidence_edges,
            "components": incidence_components,
            "cycle_rank": incidence_edges - (n + m) + incidence_components,
            "degree_histogram": _degree_histogram(incidence),
            "variable_degree_histogram": _degree_histogram(incidence[:n]),
            "clause_degree_histogram": _degree_histogram(incidence[n:]),
        },
        "primal_graph": {
            "vertices": n,
            "edges": primal_edges,
            "components": _components(primal),
            "degree_histogram": _degree_histogram(primal),
        },
        "polarity": {
            "variable_positive_negative_pair_histogram": {
                f"{positive},{negative}": count
                for (positive, negative), count in sorted(Counter(polarity_profile).items())
            }
        },
        "normalization_audit": {
            "duplicate_literals_removed": audit.duplicate_literals_removed,
            "tautological_clauses_removed": audit.tautological_clauses_removed,
            "duplicate_clauses_removed": audit.duplicate_clauses_removed,
        },
        "limitations": [
            "lossy feature vector; non-isomorphic formulas can collide",
            "not invariant under arbitrary satisfiability-preserving reductions",
            "not a treewidth, h-modularity, or proof-complexity computation",
            "does not decide satisfiability or imply a circuit/proof lower bound",
        ],
    }
    canonical = json.dumps(features, sort_keys=True, separators=(",", ":")).encode("utf-8")
    features["feature_fingerprint_sha256"] = hashlib.sha256(canonical).hexdigest()
    return features


def analyze_dimacs_file(path: str | Path) -> dict[str, object]:
    """Read and analyze a DIMACS file without changing the source artifact."""
    source = Path(path).read_text(encoding="utf-8")
    return structural_descriptor(CNF.from_dimacs(source))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dimacs", help="path to a DIMACS CNF file")
    args = parser.parse_args()
    print(json.dumps(analyze_dimacs_file(args.dimacs), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
