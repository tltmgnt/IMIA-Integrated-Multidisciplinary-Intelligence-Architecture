# Source-linked lemma catalog

The catalog accepts explicitly supplied draft statements and a mapping of problem
IDs to source SHA-256 digests. It checks identity, duplicate candidates, source
digest consistency and nonempty assumptions and proof obligations. It emits
stable JSON with proposed status and unassessed source review and proof validity.

This is a provenance and intake layer, not a source-review system. The caller
must obtain the source digest from the actual ingested artifact and check that
the locator and statement accurately reflect it. Matching digests do not
establish semantic correspondence. No automatic derivation or proof is performed.

The test fixture is an elementary integer example, not a Millennium Problem
solution. No problem-specific source-reviewed lemmas are supplied by default.
Candidate IDs use the same problem-ID and statement hashing convention as the
existing candidate intake. Catalog records are not automatically inserted into
the review ledger; integration requires explicit review and conversion.

Example: call build_catalog(entries, sources), then serialize_catalog(result).
Each entry requires problem_id, statement, source_sha256, source_locator,
assumptions and obligations. Sources must be lowercase SHA-256 hex strings.
