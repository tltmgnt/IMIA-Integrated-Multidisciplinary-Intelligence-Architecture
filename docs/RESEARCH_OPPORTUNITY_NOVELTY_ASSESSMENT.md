# IMIA Milestone 31 — Research Opportunity Validation & Scientific Novelty Assessment Ω

## Purpose

Screen Milestone 30 research directions against structured literature records. Produce auditable dossiers that distinguish substantial overlap, contested evidence, established topics with unresolved gaps, potentially novel directions requiring expert review, and insufficient literature coverage.

## Architecture and workflow

1. Accept one or more candidate directions with stable IDs, research questions, disciplines, source references, and optional concept/proposition keys.
2. Accept literature records supplied by an upstream retrieval and review process.
3. Validate required metadata: stable source ID, title, publication year, abstract/summary, disciplines, evidence references, DOI or URL, optional concept tags and proposition keys, and declared polarity.
4. Compare exact normalized titles and exact declared concept/proposition keys. Record matched works, locators, evidence references, and match types.
5. Evaluate minimum source-count and candidate-discipline coverage before assigning any novelty triage status.
6. Generate a dossier with coverage, related literature, conflict flags, reviewer questions, recommended next action, and explicit governance state.
7. Persist the report in an append-only SQLite SHA-256 hash-linked ledger.

## API

`ResearchOpportunityNoveltyAssessor(path=":memory:")`

`assess(*, assessment_id, directions, literature_records, minimum_sources=3, minimum_discipline_coverage=1, now=None)`

Each direction requires `candidate_id` (or `direction_id`), `research_question`, at least one `discipline`, and at least one `source_ref`. Optional `concept_tags` and `proposition_keys` support explicit matching.

Each literature record requires `source_id`, `title`, `publication_year`, `abstract` (or `summary`), at least one discipline, at least one evidence reference, and a DOI or URL. Optional fields are `concept_tags`, `proposition_keys`, and `polarity` (`SUPPORTS`, `CONTRADICTS`, `MIXED`, or `UNSPECIFIED`).

Also provides `verify_ledger()` and `close()`.

## Assessment statuses

- `INSUFFICIENT_LITERATURE_COVERAGE`: minimum record count or candidate-discipline coverage is not met. Novelty signal is null.
- `CONTRADICTED_OR_CONTESTED`: matched literature includes caller-declared contradictory or mixed polarity.
- `SUBSTANTIALLY_OVERLAPPING`: exact normalized title or shared proposition key indicates a strong declared overlap.
- `ESTABLISHED_TOPIC_WITH_UNRESOLVED_GAP`: shared concept tags indicate a related topic, but no exact proposition/title match is declared.
- `POTENTIALLY_NOVEL_NEEDS_REVIEW`: no declared match under sufficient minimum coverage; this is not proof of originality.

## Governance

Every dossier remains `PROPOSED_NOT_AUTHORIZED`. This module does not search literature, authenticate sources, accept hypotheses, execute experiments, commit resources, or change claim/evidence state. Human expert review and explicit authorization are mandatory.

## Epistemic and engineering limits

- Literature retrieval is an external responsibility; the module only assesses supplied records.
- DOI/URL, abstract, source identity, evidence references, polarity, and metadata are not independently authenticated.
- Matching is exact after text normalization or exact tag/key equality. No embedding similarity, semantic entailment, ontology normalization, or unit conversion is implemented.
- Source count does not establish source independence or comprehensive coverage.
- A no-match result is not evidence that no prior work exists.
- Discipline overlap is contextual only and does not imply conceptual overlap or causality.
- Caller-declared polarity is not evidence adjudication.
- `novelty_signal` is a bounded heuristic for triage, not a probability, truth score, or proof of originality.

## Validation

Eleven unit tests are authored for proposition overlap, contradictory polarity, no-match screening, insufficient coverage, topic-level overlap, exact-title matching, duplicate/missing metadata rejection, append-only ledger verification, and timezone validation. Test execution and CI results must be confirmed independently before claiming a passing build.
