# R25-12 — DRAT Parser Boundary and Typed Adjudication

## Contract

The public `verify_drat` API is strict. It validates the text-DRAT proof and rejects any semantic token after the first accepted terminal empty-clause addition. Whole-line comments and whitespace after completion remain permitted.

The separate `verify_drat_adjudicated` API uses the same DIMACS validation and DRAT semantic checker through the first accepted terminal empty clause. It does not interpret suffix records. It counts remaining whitespace-delimited semantic tokens and records the count in `DratTrace`.

- Zero suffix tokens: the typed adjudicator may return `ValidCompleteRefutation`, provided all other typed completion and execution conditions hold.
- One or more suffix tokens: interpretation is `ParsedPrefixWithUnexaminedSuffix` and outcome is `Inconclusive`.
- Malformed suffix tokens are not parsed as DRAT operations; they are counted as unexamined tokens.
- Comments are recognized using the same whole-line comment convention as the low-level parser.

The CLI command `verify-drat-adjudicated` emits the combined checker report, parser-boundary trace, and typed adjudication. It exits 0 only for `ValidCompleteRefutation`; an inconclusive result exits 2. The existing `verify-drat` command retains its strict behavior.

## Assurance boundary

The trace records a parser boundary, not a second proof parser. The prefix is validated by the existing RUP/RAT/deletion implementation; the suffix is not evaluated. A successful adjudicated outcome is bounded software evidence for this repository's text-DRAT profile. It does not establish independent execution, Lean refinement, authenticated provenance, or a P-vs-NP result.
