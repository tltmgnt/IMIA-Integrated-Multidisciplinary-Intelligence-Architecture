# Scientific Knowledge Graph and Evidence-to-Claim Traceability

IMIA 2.5 introduces an explicit, typed graph for tracing scientific claims to their declared sources, evidence, experiments, models, verification events, and results.

## Scope

The graph records relationships supplied by the caller. It does not discover facts, infer scientific semantics, authenticate source identities, or prove that a claim is true. A graph path is a provenance/relationship record, not a causal proof.

## Node types

- `source`: publication, dataset, repository, instrument record, or other origin.
- `evidence`: a captured evidence item or version.
- `claim`: a scientific proposition under review.
- `model`: a mathematical or computational representation.
- `experiment`: a test, simulation, or empirical procedure.
- `verification`: an explicit verification or review event.
- `result`: an output or reported finding.

## Edge direction and relations

Edges point from origin/prerequisite to dependent/output. Supported relations are `provides`, `supports`, `contradicts`, `tests`, `validates`, `produces`, `derived_from`, and `depends_on`. The API validates endpoint existence, relation names, and defined endpoint-type combinations. Generic `derived_from` and `depends_on` relationships require explicit caller judgment.

## Basic use

```python
from imia.knowledge_graph import ScientificKnowledgeGraph

graph = ScientificKnowledgeGraph()
graph.add_node("source:paper-1", "source", "Study publication")
graph.add_node("evidence:table-2", "evidence", "Reported measurements")
graph.add_node("claim:thermal-1", "claim", "The material reduces heat flux")
graph.add_edge("source:paper-1", "evidence:table-2", "provides")
graph.add_edge("evidence:table-2", "claim:thermal-1", "supports")

trace = graph.trace_claim("claim:thermal-1")
graph.save("scientific-knowledge-graph.json")
```

`upstream(node_id)` and `downstream(node_id)` return sorted transitive neighborhoods and terminate safely when cycles exist. `paths(source, target, max_paths=100)` returns deterministic simple paths with a caller-controlled result bound. `trace_claim(claim_id)` returns the claim and all upstream nodes and connecting edges. Graph snapshots use schema version 1 and can be loaded with `from_dict`.

## Importing an existing audit

`ScientificKnowledgeGraph.from_audit_bundle(bundle)` converts an IMIA schema-v1 single-claim audit bundle into explicit source, evidence, claim, and verification nodes. It maps source-to-evidence provenance and reviewed support/contradiction relations. Assessment relations that are irrelevant or uncertain remain in the original audit bundle; the importer does not convert them into support edges.

## Operational limitations

- IDs, labels, evidence, and relationships are caller-supplied.
- The graph is in-memory; persistence is explicit JSON snapshot export.
- The graph does not replace the TECT-X lifecycle controller, evidence assessment, source fingerprints, or dependency revalidation queue.
- It does not authenticate reviewers, sign snapshots, validate external locators, or automatically synchronize changed evidence.
- Cycles are tolerated for traversal; simple path enumeration avoids revisiting a node on a path.
- A supported edge is a recorded assessment relation, not an independent determination of truth.

Run `pytest` to execute the repository test suite.
