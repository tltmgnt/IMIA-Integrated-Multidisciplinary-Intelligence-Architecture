# M49 — Proof graph reconciliation

The reconciliation function compares direct edges in caller-declared and M48 selected-body graphs over the same node set. It reports matched, declared-but-unobserved and observed-but-undeclared edges. It validates the M48 evidence digest and records a report digest. A digest is not authentication: obtain evidence from a trusted reviewed run. Matching graphs do not prove necessity.

## Acceptance gates (pending)
- Compile and execute M48 audit on a reviewed Lean fixture, including known direct and transitive references.
- Run Python tests and inspect CI on the exact commit.
- Bind reconciliation to independently reproduced baseline and removal variants with statement and source identity checks.
- Review differences and environment provenance; reject unsupported necessity claims.
- Preserve evidence and require human review; never automatically promote a claim.

## Limits
This initial implementation is graph reconciliation only. It does not run Lean, compare proof-removal experiments, authenticate evidence, verify semantic removal, or establish logical necessity. M47's experiment runner remains separate. M48 requires a trusted reviewed source and a working Lake project; its integration is not yet verified. No production or scientific acceptance is claimed.
