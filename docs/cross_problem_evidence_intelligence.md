# Milestone 171 — Cross-Problem Evidence and Dependency Intelligence

## Purpose

Represent explicit relationships among research artifacts across the six open
Millennium Problem campaigns. The graph makes dependency gaps, stale statement
bindings, contradictions, cycles, and possible reuse visible without treating
similar mathematical structure as transferable proof.

## Model

- **Nodes** identify a problem-scoped campaign artifact: statement, evidence,
  lemma, conjecture, candidate, or proof obligation. Every node carries an exact
  statement ID/version/digest and source digest.
- **Edges** express `DEPENDS_ON`, `SUPPORTS`, `CONTRADICTS`,
  `REUSES_DEFINITION`, `POTENTIALLY_TRANSFERABLE`, or `SUPERSEDES`.
- Cross-problem relationships must be explicit `POTENTIALLY_TRANSFERABLE`
  proposals. Each proposal requires a mapping/assumption digest and begins
  `UNREVIEWED`; accepted/rejected/inconclusive are review labels only.
- Deterministic SHA-256 graph and assessment digests expose accidental
  modification. They are integrity checks, not signatures or identity proofs.

## Assessment

`assess_graph` reports dangling edges, dependency cycles, stale statement
bindings, transfer proposals and their review states, contradiction edges,
blocked nodes, shared problem pairs, and dependency-edge coverage. The optional
`current_bindings` map uses
`problem_id -> (statement_id, statement_version, statement_sha256, source_sha256)`.

A dangling edge is retained in the graph so the report can expose unresolved
references instead of silently dropping them. A contradiction remains visible
and blocks both referenced nodes. Cycles are reported, not automatically
rewritten. Transfer proposals do not copy evidence or alter target problem
records.

## Example

```python
from imia.cross_problem_evidence_intelligence import (
    EvidenceEdge, EvidenceNode, add_edge, add_node, assess_graph, create_graph,
)

graph = create_graph("portfolio-2026")
graph = add_node(graph, EvidenceNode(
    "lemma-a", "LEMMA", "riemann-hypothesis", "RH-v1", 1,
    "a" * 64, "b" * 64, "c" * 64, "candidate lemma",
))
graph = add_node(graph, EvidenceNode(
    "candidate-b", "CANDIDATE", "p-vs-np", "PNP-v1", 1,
    "d" * 64, "e" * 64, "f" * 64, "candidate structure",
))
graph = add_edge(graph, EvidenceEdge(
    "transfer-review-1", "lemma-a", "candidate-b",
    "POTENTIALLY_TRANSFERABLE", "1" * 64,
))
assessment = assess_graph(graph)
assert assessment.unreviewed_transfer_ids == ("transfer-review-1",)
```

## Validation and trust boundaries

The synthetic test suite covers graph hashing, duplicate identities, malformed
digests, explicit cross-problem transfer, review gating, dangling dependencies,
cycles, stale bindings, contradictions, and proof-state invariants.

This module does **not** inspect evidence artifacts, verify digest provenance,
authenticate contributors, infer mathematical equivalence, run experiments,
execute Lean, resolve dependencies, or establish theorem truth. A mapping digest
is a caller-provided reference, not proof that a mapping is sound. The module is
read-only with respect to theorem claims and preserves:

- `proof_validity = NOT_VERIFIED`
- `theorem_resolution = NOT_ASSESSED`
- `claim_state_mutated = false`

A future authenticated review service and independently reproduced mapping
validation are required before any transfer proposal can be relied upon.
