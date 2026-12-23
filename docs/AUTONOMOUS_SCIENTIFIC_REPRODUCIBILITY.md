# IMIA Milestone 45 — Autonomous Scientific Reproducibility, Replication & Experimental Evidence Validation Ω

## Objective

Create a repository-native, auditable record of independent replication attempts and bounded comparisons against preregistered criteria. The milestone extends M44's theory-linked prediction and observation records; it does not convert a successful computational comparison into a scientific discovery.

## Included capabilities

- Immutable source-experiment and replication records.
- Replication preregistration bound to the source protocol digest.
- Explicit laboratory, operator, and instrument identity declarations.
- Measurement value, unit, standard uncertainty, calibration reference, raw-measurement reference, and provenance reference.
- Independent-identity checks requiring laboratory, operator, and instrument identifiers all to differ from the source.
- Numeric comparison using the normalized difference \(|x_1-x_2|/\sqrt{u_1^2+u_2^2}\), compared with a preregistered threshold.
- Explicit outcomes: `CONSISTENT_WITHIN_DECLARED_TOLERANCE`, `DIVERGENT`, `INDETERMINATE`, and `NOT_COMPARABLE`.
- Append-only SHA-256 hash-linked event history with chain verification.

## Decision semantics

A consistent result means only that the supplied numeric measurements fall within the supplied uncertainty-normalized threshold and satisfy the declared comparability and independence checks. Divergence is a signal for investigation, not proof that a theory is false. Failed independence yields an indeterminate assessment. Schema or unit mismatch yields not comparable.

## Governance boundaries

- Laboratory, operator, instrument, timestamps, calibration, raw-data, and provenance references are caller-supplied declarations and are not externally authenticated.
- The uncertainty calculation assumes supplied standard uncertainties are meaningful and independent; it is not a complete statistical analysis.
- The engine does not assess statistical power, sampling design, systematic error, blinding, preregistration integrity, instrument traceability, or raw-data quality.
- No theory is automatically rejected, revised, ranked, or selected.
- No M41 claim status is changed and no evidence is automatically promoted.
- Human review and the existing governed evidence workflows remain required.

## Validation

The focused test module defines 20 tests for registration, preregistration, protocol binding, independent identity, comparability, uncertainty validation, zero-uncertainty handling, duplicate prevention, audit integrity, and non-promotion safeguards. Test authorship is not evidence of execution; CI status must be checked on the pull-request head.
