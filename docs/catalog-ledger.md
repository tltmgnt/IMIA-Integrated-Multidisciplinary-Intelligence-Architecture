# Catalog to ledger bridge

`link_catalog(entries, sources, specifications, strategies)` links explicit
catalog entries to candidates generated from formalization drafts. The source
map must come from the ingested source artifacts. Candidate identity, statement
and source digest must match. Missing candidates or mismatches raise an error.
Unlinked ledger candidates are reported separately. The returned JSON-compatible
report preserves review status and includes assumptions, obligations and locators.

This is an in-memory adapter, not a source review or proof checker. It does not
automatically populate drafts, modify the ledger, or run verification. A matching
source digest does not establish that a statement follows from its source.
Tests use an elementary integer example, not a Millennium Problem solution.
