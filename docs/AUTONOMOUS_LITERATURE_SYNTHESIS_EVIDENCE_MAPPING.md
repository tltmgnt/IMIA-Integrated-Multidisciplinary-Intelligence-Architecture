# IMIA Milestone 33 — Autonomous Literature Synthesis & Evidence Mapping Ω

## Purpose

Convert the retrieved publication metadata from Milestone 32 and explicitly reviewed claim annotations into a traceable evidence map for each research direction. This is a synthesis and audit layer, not an autonomous truth engine.

## Data flow

1. Supply a Milestone 32 retrieval report.
2. Supply research directions with stable direction identifiers and research questions.
3. Supply claim annotations that identify a source record, exact excerpt, proposition key, scope, polarity, evidence mode, methods, population, limitations, and mapped direction IDs.
4. Validate every claim's source and direction references.
5. Compare annotations by exact proposition key and normalized scope.
6. Produce per-direction dossiers, evidence-gap flags, competing-explanation prompts, and a citation-linked graph.
7. Persist the report in an append-only SHA-256 hash-linked SQLite ledger.

## API

```python
from imia.literature_synthesis import LiteratureSynthesisEngine

engine = LiteratureSynthesisEngine("literature-synthesis.sqlite")
report = engine.synthesize(
    synthesis_id="synthesis-001",
    directions=[{
        "direction_id": "D-001",
        "research_question": "Does mechanism X improve outcome Y?",
        "disciplines": ["biology"],
        "proposition_keys": ["X->Y"],
        "source_refs": ["doi:10.x/example"],
    }],
    retrieval_report=milestone32_report,
    claim_annotations=[{
        "claim_id": "C-001",
        "source_id": "doi:10.x/example",
        "excerpt": "Exact reviewed excerpt from the source.",
        "proposition_key": "X->Y",
        "polarity": "SUPPORTS",
        "evidence_mode": "DIRECT",
        "direction_ids": ["D-001"],
        "scope": "declared population and conditions",
        "method": "reported method",
        "population": "reported population",
        "limitations": ["reported limitation"],
        "independence_group": "study-or-cohort-label",
    }],
)
assert engine.verify_ledger()["valid"]
```

Polarity values: `SUPPORTS`, `CONTRADICTS`, `MIXED`, `UNSPECIFIED`.
Evidence modes: `DIRECT`, `INFERRED`. Inferred claims and graph edges remain explicitly marked and are never counted as direct findings.

## Comparison semantics

Claims are grouped only by exact proposition key and normalized exact scope. Direct support and contradiction in one group produce `CONFLICTING_DIRECT_FINDINGS`. Support across the configured number of caller-declared independence groups produces `CONVERGENT_DIRECT_FINDINGS_REQUIRES_REVIEW`, not verified replication. A single declared group is insufficient corroboration. Scope differences create separate comparison groups rather than being silently pooled.

## Outputs

- Citation-linked claim annotations retaining source title, DOI/URL, publication year, excerpt, scope, method, population, and limitations.
- Per-direction dossier with direct/inferred counts, comparisons, gaps, and reviewer actions.
- Knowledge graph with retrieval, source, claim, direction, and proposition-scope nodes.
- Explicit competing-explanation prompts when direct findings conflict.
- Provenance digests and append-only report ledger.

## Validation

The tests cover source and direction referential integrity, missing annotations, direct conflict, declared corroboration thresholds, scope separation, direct-versus-inferred treatment, duplicate IDs, and ledger immutability/integrity.

## Epistemic and operational limits

- Claim annotations are explicit upstream/reviewer inputs. This milestone does **not** automatically extract claims from abstracts or full text.
- Excerpts and annotations are not authenticated; reviewers must verify them against the source publication.
- Crossref metadata and abstracts are not full-text access and do not establish peer review, source quality, or comprehensive search coverage.
- Proposition keys and scopes are exact structured labels; no semantic entailment, ontology mapping, unit conversion, or causal inference is implemented.
- Independence groups are caller-declared and are not independently verified.
- Agreement/contradiction classifications are triage signals, not scientific truth adjudication.
- No hypothesis is accepted, experiment executed, resource committed, or claim/evidence state changed.

## Governance

All synthesis dossiers remain review-required. Human reviewers must verify citations and excerpts, assess methodological quality and bias, check independence and comparability, and reconcile conflicting findings before any downstream scientific state transition.
