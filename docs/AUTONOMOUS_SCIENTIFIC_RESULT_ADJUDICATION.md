# IMIA M40 — Autonomous Scientific Result Adjudication & TECT-X Evidence-State Transition Ω

## Purpose

M40 consumes an M39 evidence-verification package and records an explicit, human-governed scientific adjudication. It separates evidence-gate completion from the decision that a scientific claim is supported, rejected, inconclusive, or requires further testing.

## Required controls

- M39 report schema and report ID must be present.
- M39 must not already accept the claim, update the hypothesis, or authorize a TECT-X transition.
- The package must be bound to an M38 report ID and SHA-256 digest.
- At least two distinct reviewers must independently attest to the exact canonical M39 package digest.
- Each reviewer supplies qualifications, role, decision, rationale, timestamp, attestation, and `NONE_DECLARED` conflict-of-interest declaration.
- Reviewer decisions must be unanimous. Disagreement raises an error and creates no transition.
- A separate authorized adjudication authority must attest to the same package digest and consensus decision.
- Only a case in `UNDER REVIEW` may transition through this interface.
- `SUPPORT` is permitted only when M39 state is `VERIFIED_EVIDENCE_PENDING_ADJUDICATION`.

## TECT-X decision mapping

| Human decision | TECT-X state |
|---|---|
| SUPPORT | SUPPORTED |
| REJECT | REJECTED |
| INCONCLUSIVE | INCONCLUSIVE |
| FURTHER_TESTING | FURTHER TESTING |

The transition record binds the M39 package digest and M38 source report identity. A SUPPORT decision records human adjudication; it is not an automated theorem proof or universal guarantee of scientific truth.

## Trust boundaries

The module records reviewer and authority attestations but does not cryptographically authenticate identities or signatures. Qualifications, institutional delegation, independence, and conflict declarations require external governance verification. It does not re-fetch M39 source artifacts, rerun experiments, or recalculate statistics. A trusted identity/signature service and institutional governance process should be integrated before operational deployment.

## Persistence

Adjudication records are written to an append-only SQLite ledger with a SHA-256 hash chain. The ledger detects record alteration relative to its chain; it does not provide an external timestamp authority or prevent privileged database replacement.

## Governance invariants

- No automated score or model output can create a SUPPORT decision.
- Unanimous reviewer decisions and a separate authority attestation are required.
- SUPPORT requires M39's complete evidence gate.
- Reviewer disagreement blocks state transition.
- The decision and rationale are preserved for audit.
- Tests are authored but must run in the repository's supported CI environment before merge.

## Files

- `src/imia/autonomous_scientific_result_adjudication.py`
- `tests/test_autonomous_scientific_result_adjudication.py`
