# ALR Durable Scheduler — Event Coverage Requirements

Coverage is measured independently across detection, classification, handling, evidence, recovery, and governance. An event is not covered because it appears in documentation or has a test name.

## Promotion gates

- `NOT_IMPLEMENTED`: required runtime behavior does not exist.
- `NOT_TESTED`: behavior or one or more dimensions lack executable tests.
- `PASS`: executable tests and exact-head evidence exist for every required dimension.
- `FAIL`: an executable assertion or required invariant failed.
- `BLOCKED`: validation cannot proceed because required infrastructure or evidence is unavailable.
- `NOT_APPLICABLE`: only with an explicit scope justification.

For each dimension, report numerator, denominator, excluded events, and exclusion rationale. The scheduler catalog currently records 0 accepted exact-head evidence items out of 19 eventualities for each dimension; this is not a statement that source code is absent.

## Critical event gate

Critical eventualities ALR-SCHED-002, 003, 006, 007, 008, 010, 011, 013, 014, 016, and 018 must not be promoted to PASS without executable handling, evidence, recovery, and governance tests.

`C_Ω` may be computed only from measured dimension rates with justified denominators. A zero accepted-evidence numerator means the multiplicative score is zero; missing measurements must never be silently treated as one.

## Evidence binding

Each accepted test record must bind the exact repository commit, test artifact or workflow URL, artifact digest, result, and relevant event ID. Relevant changes to source, schema, dependencies, or toolchain invalidate the affected evidence until revalidation.
