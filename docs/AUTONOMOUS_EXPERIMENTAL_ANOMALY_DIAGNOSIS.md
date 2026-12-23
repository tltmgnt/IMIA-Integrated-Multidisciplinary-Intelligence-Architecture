# IMIA Milestone 46 — Experimental Anomaly Detection & Evidence Reconciliation Ω

## Objective
Provide transparent, evidence-bounded triage for differences between source experiments and independent replications.

## Capabilities
- Accepts immutable source and replication evidence summaries.
- Detects declared differences in uncertainty, calibration references, protocol digest/deviations, provenance, environment, sample/population, and analysis pipeline.
- Preserves multiple competing cause hypotheses rather than selecting a single asserted root cause.
- Labels every cause hypothesis `UNVERIFIED_HYPOTHESIS`.
- Produces unresolved questions and practical independent-review checks.
- Records a hash-linked append-only audit event.

## Interpretation
The engine is a rule-based triage aid. It maps caller-supplied indicators to candidate explanations. It does not infer causality, inspect raw data, authenticate records, or establish which explanation is correct. An unexplained discrepancy remains explicitly unexplained.

## Governance
All reports require human review. The module does not reject theories, revise models, change claim status, or promote evidence. Downstream M41–M45 workflows remain separate and governed.

## Limitations
Inputs are declarations and references, not verified underlying artifacts. The implementation does not run statistical tests, inspect instruments, verify calibration traceability, or quantify environmental confounding. A flagged difference is a reason to investigate, not proof of failure.
