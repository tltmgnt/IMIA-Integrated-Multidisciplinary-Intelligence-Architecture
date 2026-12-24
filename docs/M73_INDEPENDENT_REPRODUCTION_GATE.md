# M73 — Independently Controlled Reproduction Eligibility Gate

## Purpose

M73 adds a fail-closed packet validator that combines the existing Ed25519 signed-verifier receipt with external verifier enrollment, organizational separation, source/environment provenance, verifier-controlled execution declarations, and conflict-of-interest review metadata.

## Required evidence

- Existing signed verification record and trusted verifier public key.
- Externally supplied reproduction registry enrollment for the verifier key and organization, including approval scope for the problem.
- Distinct candidate and verifier organization identifiers.
- Distinct candidate and verifier implementation identifiers and source digests.
- Frozen input, candidate output, verifier output, dependency-lock, execution-environment, and execution-log SHA-256 digests.
- Verifier-controlled execution declaration and candidate artifact receipt before execution.
- Timezone-aware receipt/start/completion timestamps in chronological order.
- Conflict-of-interest review with an explicit no-conflict result.
- A reference to the external review record.

## Status semantics

The only positive status is `ELIGIBLE_FOR_EXTERNAL_REVIEW`. The validator does not return an accepted or verified independent reproduction. It always sets `independent_reproduction_verified=false` and `claim_promotion=false`.

The verifier registry and public-key trust map must be supplied by an external governance authority. The code does not create that trust authority or authenticate the real-world truth of organization, custody, conflict, or execution declarations. Those require external audit and reviewer action.

## Tests

Tests cover valid signed eligibility, same-organization rejection, candidate-controlled execution rejection, missing custody attestation, conflict-of-interest failures, mismatch outcomes, malformed digests, untrusted enrollment, scope restrictions, signature tampering, and timestamp validity.
