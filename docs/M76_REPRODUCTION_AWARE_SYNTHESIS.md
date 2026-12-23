# M76 — Reproduction-Aware Cross-Campaign Synthesis

M76 indexes M73/M74 execution-ledger records and M75 reproduction attempts, then attaches the reproduction coverage of supporting primary runs to cross-campaign findings.

Per-primary states: `MISSING`, `MATCHED_OUTPUT`, `OUTPUT_MISMATCH`, `FAILED`, `MIXED_OUTCOMES`, and `UNASSESSED`. A campaign run absent from the ledger is reported separately as `NOT_IN_LEDGER`; it must not be conflated with a known primary run that has no reproduction attempt. Aggregate states include `MISSING`, `PARTIAL`, `REVIEW_REQUIRED`, and `REPRODUCTION_FAILED_OR_INCOMPLETE`. Invalid ledgers produce `INVALID_LEDGER`.

Canonical output equality is an execution comparison, not scientific validation. Distinct implementation/environment identifiers do not prove independence. Matching bounded probes do not establish mathematical equivalence, causality, transfer across domains, or theorem truth. Mismatch requires review; failure is not automatically mismatch; missing or unindexed coverage is never success. A completed reproduction without an explicit comparison is unassessed and requires review. Invalid ledgers fail closed.
