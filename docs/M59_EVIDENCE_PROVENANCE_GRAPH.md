# M59 — Cross-Session Evidence Provenance & Reproducibility Graph Ω

M59 adds a persistent SQLite provenance graph for linking scientific claims,
research sessions, experiments, artifacts, reviews, decisions, datasets,
verifiers, and hypotheses.

## Model

Nodes have stable caller-supplied identifiers, a controlled type, optional
session membership, JSON metadata, and a caller-supplied creation-time string.
Directed typed edges express provenance relationships. Edge direction is
source to target: the source is recorded as provenance for the target under
the edge's declared relationship.

Supported edge types include GENERATED, USED_INPUT, SUPPORTS, CHALLENGES,
REVIEWED, DECIDED, DEPENDS_ON, REPRODUCES, and DERIVED_FROM.

## Implemented capabilities

- Persist and reopen a graph across research sessions.
- Associate records with registered SESSION nodes.
- Query ancestors, descendants, session membership, and cross-session links.
- Export a deterministic JSON-compatible graph snapshot.
- Reject missing endpoints, unsupported types, invalid metadata, and cycles.
- Enforce immutable node and edge rows through SQLite update/delete triggers.
- Verify foreign-key consistency, record encoding, allowed types, and DAG shape.

## Validation

Run:

```bash
python -m pytest tests/test_m59_evidence_provenance_graph.py
```

Tests cover restart persistence, deterministic export, ancestry/descendant
traversal, cross-session links, cycle rejection, session validation, immutable
records, and metadata/type validation.

## Assurance limits

The graph records provenance assertions; it does not independently verify
that an experiment occurred, authenticate a reviewer, validate a timestamp,
or establish the truth of a claim. Metadata identifiers and artifact digests
must be linked to independently retained source artifacts and verified by
separate processes. This graph is complementary to M58's decision ledger; it
does not replace its event-history checks or turn a reviewed candidate into a
formal mathematical proof.
