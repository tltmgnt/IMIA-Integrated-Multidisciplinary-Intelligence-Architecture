# M49 — Proof graph reconciliation

Compares declared edges with M48 selected direct proof-body references.
The result distinguishes matching, declared-only and extracted-only edges.
The evidence digest detects changes, not authenticity or correctness.

## Status and limits
Synthetic tests are authored; execution and real Lean integration are not
confirmed. The selected graph excludes type dependencies and external nodes.
Declared-only does not mean unnecessary; extracted-only does not establish
logical necessity. This module does not run removal experiments, validate
the extraction provenance independently, or promote scientific claims.

## Acceptance gates
1. Compile and run M48 against a reviewed Lean fixture.
2. Reproduce baseline and removal variants using M46/M47.
3. Bind results to source, toolchain and environment.
4. Review graph differences and independently verify evidence.
5. Run CI and require human review before acceptance.
