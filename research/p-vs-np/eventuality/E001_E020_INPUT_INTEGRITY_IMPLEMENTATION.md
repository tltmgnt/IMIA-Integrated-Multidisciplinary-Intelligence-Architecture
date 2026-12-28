# E001–E020 — CNF input-integrity implementation slice

**Implementation status:** classifier and focused Rust tests added on the PR branch. Hosted compilation, tests, Clippy, and central workflow-intake validation are pending. No event is marked VERIFIED and no coverage PASS is claimed by this document.

## Scope

The implementation is in `rust/imia-cnf/src/eventuality.rs`, exported by `rust/imia-cnf/src/lib.rs`. It reuses the existing DIMACS parser and SHA-256 dependency. It does not create another registry or persistence store.

`assess_dimacs_input` accepts immutable raw bytes and optional trusted expectations. It returns:
- the SHA-256 digest of the exact original bytes;
- a parsed formula, when parsing succeeds;
- event candidates with evidence strings;
- a canonical serialization digest, when available;
- the parser diagnostic when parsing fails.

The original input is never rewritten or normalized in place. Canonical bytes are a separate comparison result.

## Event mapping

| ID | Condition | Detection basis |
|---|---|---|
| E001 | Valid CNF input | Existing DIMACS parser succeeds |
| E002 | Empty formula | Zero variables and zero clauses |
| E003 | Empty clause | At least one parsed clause has width zero |
| E004 | Zero variables | Header declares zero variables |
| E005 | Zero clauses | Parsed clause list is empty |
| E006 | Duplicate literals | Repeated same-polarity variable within a clause |
| E007 | Duplicate clauses | Same literal multiset after order normalization |
| E008 | Tautological clause | A variable occurs in both polarities in one clause |
| E009 | Out-of-range variable | Existing parser rejects literal outside declared range |
| E010 | Invalid literal encoding | Existing parser rejects malformed literal token or unterminated clause |
| E011 | Malformed DIMACS header | Header syntax/count parsing/placement failure |
| E012 | Declared clause count mismatch | Existing parser rejects too many or too few clauses |
| E013 | Declared variable count mismatch | Compare parsed header with supplied expected variable count |
| E014 | Clause histogram mismatch | Compare recomputed width histogram with supplied expected histogram |
| E015 | Variable/clause literal count mismatch | Compare recomputed literal total with supplied expected total |
| E016 | Input digest mismatch | Compare exact raw-byte digest with supplied expected digest |
| E017 | Input changes after capture | Compare exact raw-byte digest with previously captured digest |
| E018 | Equivalent formulas with different encodings | Two encodings parse to the same Formula but raw bytes differ |
| E019 | Noncanonical serialization | Exact original bytes differ from the separate canonical serialization |
| E020 | Unsupported encoding | Non-ASCII or invalid UTF-8 input is rejected without reinterpretation |

E013–E017 require the corresponding expected manifest/capture value. Without that context, the classifier does not invent a mismatch. E018 is deliberately a parsed-structure equivalence check, not a general SAT-equivalence decision procedure.

## Test coverage added

The Rust test module exercises:
- valid input and empty-CNF semantics;
- duplicate literals, duplicate clauses, and tautologies;
- malformed headers, clause-count mismatch, out-of-range literals, and malformed literal tokens;
- variable-count, clause-histogram, literal-count, expected-digest, and captured-digest mismatches;
- alternate equivalent encodings and canonical serialization differences;
- unsupported byte encodings.

These tests are implementation tests for the classifier. They do not yet prove that occurrences are durably appended, that TECT-X authorizes transitions, or that recovery and independent reproduction work.

## Integration boundary and remaining work

The classifier emits event candidates only. The next implementation step must adapt those candidates to the existing append-only `ResearchEventStore` event envelope, preserve exact input bytes/digest references, resolve evidence through `CampaignEvidenceRegistry`, and require TECT-X authorization before dependent work proceeds.

Until those integrations and their failure-injection/replay tests exist:
- do not set E001–E020 to VERIFIED;
- do not set evidence-persistence, recovery, or governance coverage to PASS;
- do not count documentation or classifier-only tests as end-to-end event coverage;
- keep the universal registry's current conservative statuses.

The CI workflow now includes the Rust CNF crate's compile, test, and Clippy gates, in addition to the assurance crate and catalog/registry contract validation.
