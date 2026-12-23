# IMIA Milestone 34 — Autonomous Semantic Claim Alignment & Scientific Ontology Normalization Ω

## Purpose

Normalize terminology and compatible measurement units across explicitly annotated scientific claims while preserving the source wording, registry version, and every unresolved ambiguity. The engine proposes candidate alignments; it does not certify semantic equivalence.

## Data model

### Ontology concept

Each caller-supplied concept has:
- `concept_id`: stable identifier within the supplied ontology.
- `preferred_label`: canonical display label.
- `aliases`: explicit alternate labels.
- `domain`: discipline or domain label.

The supplied `ontology_version` is retained in every report. An alias that maps to multiple concept IDs is marked ambiguous. Unmapped terms are not guessed.

### Claim

Each claim contains:
- `claim_id`, `source_id`
- `subject`, `predicate`, `object`
- `scope`
- optional `quantity: {value, unit}`

The original proposition and original quantity are retained alongside normalized values.

## API

```python
from imia.semantic_claim_alignment import SemanticClaimAlignmentEngine

engine = SemanticClaimAlignmentEngine("semantic-alignment.sqlite")
report = engine.align(
    alignment_id="align-001",
    ontology_version="my-ontology-2026.1",
    ontology_concepts=[
        {"concept_id":"BIO:001", "preferred_label":"body mass",
         "aliases":["body weight"], "domain":"biology"},
        {"concept_id":"REL:001", "preferred_label":"increases",
         "aliases":["raises"], "domain":"relation"},
        {"concept_id":"OUT:001", "preferred_label":"blood pressure",
         "aliases":["arterial pressure"], "domain":"physiology"},
    ],
    claims=[
        {"claim_id":"C1", "source_id":"S1", "subject":"body weight",
         "predicate":"raises", "object":"arterial pressure",
         "scope":"adult cohort", "quantity":{"value":1000,"unit":"g"}},
    ],
)
assert engine.verify_ledger()["valid"]
```

## Unit normalization

The built-in registry converts a deliberately limited set of mass, length, time, temperature, pressure, and volume units to explicit base units. Temperature conversion includes an affine offset. Unknown units are preserved and flagged; no unit is inferred from context. Incompatible dimensions are reported instead of compared.

## Alignment semantics

Claims are grouped only when subject, predicate, object, and normalized exact scope labels resolve to the same key. The resulting group is labeled `CANDIDATE_EQUIVALENCE_REQUIRES_SCOPE_AND_EXPERT_REVIEW`. Scope equivalence is never automatically certified. Quantity comparisons are separate from proposition alignment and disclose differing values, unknown units, and incompatible dimensions.

## Validation

12 unit tests cover alias alignment, preservation of original language, unit conversions, unknown units, incompatible dimensions, ambiguous and unmapped terms, scope caveats, duplicate identifiers, non-finite quantities, temperature conversion, and ledger immutability.

## Epistemic boundaries

- No LLM, embeddings, ontology discovery, or semantic entailment is used.
- Alias mappings are supplied by the caller and require ontology governance.
- Exact alias matching does not prove author intent or scientific equivalence.
- Scope text normalization does not resolve population, intervention, comparator, outcome, time, or experimental-condition differences.
- The unit registry is intentionally limited; unknown or ambiguous units require review.
- Candidate alignment does not imply findings agree, methods are comparable, causality is established, or the underlying claim is true.
- The engine does not change claim/evidence states or authorize experiments.

## Governance

Reviewers should approve ontology additions and alias mappings, validate source terminology, check scope and measurement definitions, and resolve ambiguous concepts before using candidate alignments in downstream evidence synthesis. Reports are recorded in an append-only SHA-256 hash-linked SQLite ledger.
