# M76 — Reproduction-Aware Cross-Campaign Synthesis

M76 indexes M73/M74 execution-ledger records and M75 reproduction attempts, then attaches the reproduction coverage of supporting primary runs to cross-campaign findings.

States: `MISSING`, `MATCHED_OUTPUT`, `OUTPUT_MISMATCH`, `FAILED`, `MIXED_OUTCOMES`, `INVALID_LEDGER`. Aggregate states include `PARTIAL`, `REVIEW_REQUIRED`, and `REPRODUCTION_FAILED_OR_INCOMPLETE`.

Canonical output equality is an execution comparison, not scientific validation. Distinct implementation/environment identifiers do not prove independence. Matching bounded probes do not establish mathematical equivalence, causality, transfer across domains, or theorem truth. Mismatch requires review; failure is not automatically mismatch; missing coverage is never success. Invalid ledgers fail closed.
