# Milestone 159 — Integrated Proof Acceptance and Mathematical Research Gate

## Purpose

Join the formal proof-integrity gate, authenticated Lean kernel attestation,
independent kernel replay, signed environment assessment, benchmark result,
and independent mathematical review into a single read-only decision.

## Decision semantics

- `ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW`: all supplied evidence bindings and
  review/reproduction thresholds pass. This is not theorem acceptance.
- `BLOCKED`: evidence is missing, stale, mismatched, challenged, inconclusive,
  unreproduced, or violates a proof-state invariant.
- `REJECTED`: the independent mathematical review explicitly rejects the case.

The gate does not mutate a proof registry or claim state. Every output preserves
`proof_validity=NOT_VERIFIED` and `claim_state_mutated=false`.

## Required joins

1. Proof integrity assessment must match the exact certificate and claim, pass
   the formal-check and traceability gates, have no unresolved dependencies,
   and use only case-approved axioms.
2. Original kernel attestation must match the candidate, formal statement,
   statement version, statement digest, source digest, and accepted kernel result.
3. Independent replay must match candidate, statement identity/version, source,
   original attestation ID, and have `INDEPENDENT_REPLAY_CONFIRMED`.
4. Environment assessment must match the replay ID, have a valid assessment
   digest, and be `ENVIRONMENT_ATTESTED` and authenticated.
5. Independent review report must bind the exact benchmark report and case.
   The case must be `REVIEW_READY` and `REPRODUCED`, have the configured
   number of distinct supporting reviewer IDs, and have no challenges,
   rejections, inconclusive decisions, or unresolved issues.

## Trust boundaries

The gate revalidates replay and environment assessment record digests and the
independent review report. The environment assessment's HMAC verification
remains an upstream responsibility. Reviewer IDs and organizations remain
caller-supplied assertions; this module does not authenticate people or
independence. A positive decision is eligibility for external final review,
not mathematical truth, CMI acceptance, or a Millennium Prize solution.

## Registry

Reports are immutable, deterministic, append-only snapshots. Duplicate workflow
IDs and digest/aggregate tampering are rejected.
