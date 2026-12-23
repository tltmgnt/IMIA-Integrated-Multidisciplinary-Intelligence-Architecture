# IMIA Milestone 32 — Autonomous Scientific Literature Retrieval & Source Provenance Ω

## Purpose

Retrieve scholarly work metadata from Crossref using explicit user-supplied search queries, preserve query and record provenance, deduplicate results, and report incomplete or failed retrieval. Produce a normalized subset compatible with Milestone 31's novelty assessor.

## Provider and API

The first provider adapter is Crossref REST Works API:

`https://api.crossref.org/works`

The retriever uses Crossref bibliographic search with cursor pagination. The HTTP transport is injectable; production defaults to Python's standard-library `urllib`, while tests use deterministic fake responses. A contact email can be supplied using `mailto`. Configure a conservative `pause_seconds` when retrieving multiple pages.

## API

`CrossrefLiteratureRetriever(path=":memory:", transport=None, timeout=20, pause_seconds=0.0)`

`search(*, retrieval_id, queries, rows_per_page=20, max_pages=2, mailto=None, now=None)`

Limits: 1–100 rows per page and 1–20 pages per query. The caller controls query scope and pagination depth. The response includes:
- Per-query endpoint, pages, provider-reported total, errors, page digests, and completion status.
- Per-record DOI or Crossref identifier, title, year, abstract, subject labels, authors, URL, retrieval query, timestamp, page and item position, raw-item digest, and normalized-record digest.
- DOI-first deduplication, with normalized title/year fallback.
- A `novelty_assessment_records` subset with the required Milestone 31 fields; records missing abstracts remain in the audit record but are excluded from this subset.
- Append-only SQLite SHA-256 hash-linked retrieval report ledger with `verify_ledger()`.

## Workflow

1. Submit explicit bibliographic queries and retrieval limits.
2. Query Crossref and follow its cursor while within the configured page cap.
3. Capture raw response page digests and source-level metadata.
4. Normalize records and retain query-level provenance.
5. Deduplicate by DOI, then normalized title/year when DOI is unavailable.
6. Report failures, partial pages, missing abstracts, and records eligible for Milestone 31.
7. Submit `novelty_assessment_records` to `ResearchOpportunityNoveltyAssessor.assess(...)` after reviewing candidate discipline mapping and source coverage.

## Governance and epistemic limits

- Crossref metadata retrieval does not authenticate source identity, peer-review quality, scientific rigor, or truth.
- Query results are not a comprehensive systematic review; coverage is bounded by the query, Crossref index, page cap, and returned metadata.
- Crossref subjects may be absent, broad, or inconsistent; they are not automatically equivalent to Milestone 31 candidate discipline labels.
- Abstracts may be absent; those works are preserved but excluded from the Milestone 31 adapter output.
- DOI and title/year deduplication is conservative and may need human disambiguation.
- This milestone does not retrieve full text or automatically search other indexes, preprints, patents, books, or grey literature.
- No novelty determination, hypothesis acceptance, experiment execution, resource commitment, or claim/evidence state transition occurs automatically.

## Validation

Ten unit tests are included for normalized retrieval, cursor pagination, query provenance, DOI deduplication, missing abstracts, provider failures, pagination coverage, malformed responses, ledger integrity, and timezone validation. They are authored but require repository CI or local execution before a passing test claim.
