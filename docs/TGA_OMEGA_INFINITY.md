# TGA-Ω∞ — Recursive Topological Gap Intelligence

## Purpose

TGA-Ω∞ is a bounded, evidence-aware structural comparison and recursive gap
decomposition capability for IMIA. It compares an explicitly supplied current
system state with an explicitly supplied target state, then recursively analyzes
caller-defined subgaps.

It is a diagnostic and planning capability. It is not an autonomous theorem
prover, causal discovery system, semantic-equivalence checker, or scientific
truth oracle.

## State representation

A `TopologyState` contains:

- nodes: unique entity/capability identifiers;
- edges: undirected structural relationships represented as endpoint pairs;
- constraints: caller-declared constraint identifiers and expected values;
- evidence: caller-declared evidence identifiers and required status labels.

The implementation validates graph references and computes the following
descriptive graph invariants on the undirected projection:

- node count;
- edge count;
- connected-component count;
- cycle rank `E - V + C`.

Cycle rank is the dimension of the graph's cycle space for a finite undirected
graph. It is not a homology computation and should not be interpreted as a
complete topological characterization.

## Gap dimensions

The comparison reports, without collapsing them into an uncalibrated universal
score:

1. missing target nodes;
2. extra current nodes;
3. missing target edges;
4. extra current edges;
5. mismatched declared constraints;
6. unmet declared evidence-status requirements;
7. differences in descriptive graph invariants.

The target is supplied by the caller. TGA does not infer what the target should
be, and a matching state does not prove that the target is scientifically valid.

## Recursive decomposition

A `GapDefinition` packages a label, current state, target state, and explicitly
declared child gaps. `RecursiveTGAAnalyzer` traverses this hierarchy with
configurable `max_depth` and `max_nodes` limits.

The analyzer reports `DEPTH_LIMIT`, `NODE_BUDGET_EXHAUSTED`, and
`CYCLE_DETECTED` rather than silently treating truncated work as complete.
Duplicate gap identifiers are rejected.

The recursive hierarchy is supplied by the caller; the first implementation
does not automatically invent child gaps or assert that every gap is reducible.
Irreducible, conflicting, circular, or underspecified gaps require explicit
human or agent-authored definitions and review.

## ResearchOS / TECT integration boundary

The result includes explicit non-claims:

- causality: NOT_ASSESSED;
- evidence authenticity: NOT_ASSESSED;
- scientific validity: NOT_ASSESSED;
- formal proof: NOT_ASSESSED;
- human review: NOT_PERFORMED;
- claim promotion: NOT_AUTHORIZED.

ResearchOS may use the report as an input to evidence review. TECT remains
responsible for governing claim-state transitions. Neither integration should
promote a claim solely because a structural comparison has no remaining gaps.

## Example

```python
from imia.tga_omega import (
    GapDefinition, TopologyState, analyze_recursive_gap,
)

current = TopologyState(nodes=("problem", "experiment"))
target = TopologyState(
    nodes=("problem", "experiment", "independent_review"),
    edges=(("problem", "experiment"), ("experiment", "independent_review")),
    evidence={"reproduction": "REPRODUCED"},
)
root = GapDefinition("research-assurance", "Research assurance", current, target)
report = analyze_recursive_gap(root, max_depth=6, max_nodes=100)
assert report["root"]["comparison"]["status"] == "GAPS_IDENTIFIED"
```

## Command-line interface

Create a JSON file with `gap_id`, `label`, `current`, `target`, and optional
recursive `children`. Each state accepts `nodes`, `edges`, `constraints`,
and `evidence`.

```bash
imia tga examples/research_gap.json --out tga-report.json --max-depth 8 --max-nodes 256
```

The command exits with status 2 when the recursive analysis is incomplete due
to a configured budget or cycle guard. Invalid JSON or invalid graph structure
raises a validation error.

## Validation

Run:

```bash
pytest tests/test_tga_omega.py
ruff check src/imia/tga_omega.py tests/test_tga_omega.py
```

These tests validate software behavior only. They do not establish mathematical
theorems, scientific validity, evidence authenticity, causal effects, or
independent reproduction of research findings.
