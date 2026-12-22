# IMIA Milestone 215 — Six-Problem Evidence Coverage and Adjudication Dashboard

## Objective

Aggregate explicitly supplied evidence, reproduction, blockers, and adjudication states for the six Millennium Problem dossiers. The dashboard is a portfolio observability layer; it does not solve a problem, certify a proof, or infer absent evidence.

## Implementation

- `src/imia/six_problem_evidence_dashboard_215.py` defines validated dossier snapshots and deterministic portfolio reports.
- The six configured dossiers are Riemann Hypothesis, P vs NP, Navier–Stokes, Yang–Mills, Birch–Swinnerton-Dyer, and Hodge.
- Seven evidence classes are tracked: problem statement, formal statement, candidate artifact, execution receipt, runner attestation, independent reproduction, and adjudication report.
- Missing dossiers and missing evidence remain explicit. Coverage is calculated from supplied references only.
- Blockers are preserved and augmented for missing evidence, reproduction state, and unresolved adjudication.
- Consensus states require at least two accepted reviewers across at least two organizations in the supplied snapshot.
- The dashboard is content-addressed and tamper-checkable.

## State and safety boundaries

A dossier is marked `review_ready` only when all required evidence classes are supplied, reproduction is `REPRODUCED`, no blockers remain, and adjudication is `NOT_REQUIRED` or a consensus state. This is an operational readiness label, not proof acceptance.

Every report fixes:
- `proof_validity = NOT_VERIFIED`
- `theorem_resolution = NOT_ASSESSED`
- `claim_state_mutated = false`

The dashboard does not authenticate evidence references, independently verify reproduction receipts, validate reviewer credentials, or establish the truth of an adjudication. Those require upstream trusted services and independent audit.

## Validation

Nine synthetic unit tests cover empty portfolios, full and partial evidence, reproduction blockers, disputed adjudication, duplicate dossiers, reviewer-count constraints, tamper detection, and custom scope validation. These tests are authored but are not claimed as passing until CI executes them.

## Operational use

Call `build_portfolio_dashboard` with real `DossierSnapshot` records produced by trusted upstream adapters. Do not populate missing fields with placeholders to increase coverage. Preserve source revision identifiers so each dashboard can be traced to its input snapshot.
