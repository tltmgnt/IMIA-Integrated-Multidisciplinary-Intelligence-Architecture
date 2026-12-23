# IMIA Milestone 35 — Autonomous Scientific Knowledge Graph Integration & Cross-Disciplinary Reasoning Ω

## Purpose

Integrate the outputs of Milestone 32 literature retrieval, Milestone 33 literature synthesis, and Milestone 34 semantic claim alignment into one provenance-preserving graph. This module extends the existing repository knowledge-graph capability through a separate integration adapter; it does not replace or silently migrate the legacy graph schema.

## API

```python
from imia.scientific_knowledge_graph_integration import ScientificKnowledgeGraphIntegrator

engine = ScientificKnowledgeGraphIntegrator("scientific-knowledge-graph.sqlite")
report = engine.integrate(
    integration_id="campaign-001",
    retrieval_report=retrieval_report,
    synthesis_report=synthesis_report,
    alignment_report=alignment_report,
)
assert engine.verify_ledger()["valid"]
```

The three input reports must carry the expected schema identifiers. The synthesis report must reference the supplied retrieval report ID. Claim identifiers are joined across the synthesis graph and semantic alignment report; unknown source references are rejected.

## Graph model

Node categories include retrieval/synthesis/alignment reports, source publications, annotated claims, normalized scientific concepts, normalized proposition candidates, disciplines, knowledge gaps, and hypotheses.

Relationships include support, contradiction, uncertainty, explicit dependency, normalization, mapping, gap, and candidate cross-disciplinary links. Support/contradiction labels are retained from upstream claim annotations and do not adjudicate truth. Dependency edges are imported only when explicitly declared by an upstream reviewer; the adapter does not infer dependencies from graph proximity.\n\nEvery relationship contains:
- source and target node identifiers;
- a controlled relationship label;
- `evidence_mode` (`DIRECT` or `INFERRED`);
- `review_status` (`UNREVIEWED` or `REVIEWED`);
- upstream report provenance references;
- relationship-specific metadata.

The adapter preserves upstream report digests, source record digests, original terminology, ontology aliases, and ontology version. Duplicate edges are deterministically collapsed by endpoint and relationship.

## Cross-disciplinary reasoning and gap detection

A shared normalized concept associated with multiple source discipline labels is emitted as a candidate cross-disciplinary bridge. This is a metadata-based discovery signal, not proof of a common mechanism.

A possible relational chain is identified when the object concept of one normalized claim is the subject concept of another. The engine records a knowledge-gap candidate and proposes a research question for review. It does not create a causal edge, infer a mechanism, or state that the chain is scientifically valid.

Hypotheses remain `UNVERIFIED_HYPOTHESIS`, have `evidence_mode=INFERRED`, and require expert review. Inferred edges are never counted as direct evidence.

## Provenance and integrity

The integration report records IDs and SHA-256 digests of all three upstream reports. Reports are stored in an append-only SQLite ledger with a hash chain. `verify_ledger()` checks each record against its predecessor and recomputed digest.

## Validation

The accompanying 15-test suite covers report-schema validation, cross-report linkage, source and concept integration, support/contradiction/dependency representation, cross-disciplinary candidate creation, gap/hypothesis generation, inferred-evidence separation, graph endpoint validation, provenance digests, and ledger immutability/integrity.

## Epistemic and operational limits

- Retrieved metadata and caller-supplied claim annotations are not independently authenticated by this adapter.
- Ontology mappings are explicit registry lookups; they do not establish semantic equivalence or author intent.
- Discipline labels may be broad, missing, or inconsistent.
- A shared concept or a possible relational chain does not establish causality or a mechanism.
- Graph gaps may reflect incomplete source coverage or missing annotations rather than missing scientific knowledge.
- Hypotheses are prompts for expert review and experimental design, not accepted findings.
- No claim/evidence state changes, experiment execution, or resource authorization occurs.
- The existing `imia.knowledge_graph.ScientificKnowledgeGraph` API remains unchanged.

## Governance

Reviewers should validate source excerpts, ontology definitions, population and method scope, discipline assignments, candidate relationships, and hypothesis testability before downstream use. Only an explicit external review process may change review status; this integration engine does not promote inferred relationships to direct evidence.
