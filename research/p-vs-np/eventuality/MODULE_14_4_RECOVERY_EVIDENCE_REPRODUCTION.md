# Module 14.4 — Recovery Evidence and Independent Reproduction Records

## Objective

Persist a traceable, append-only record that a registered campaign reproduction artifact passed the repository's existing consistency checks. Keep the record available for later independent review without converting a digest match into an assertion of scientific truth.

## Existing contract reused

The implementation reuses `CampaignEvidenceRegistry.validate_campaign`, which checks the primary output digest, reproduction payload digest, exact output agreement, evidence references, and distinct primary/reproduction implementation, operator, and environment identifiers.

## New event

`INDEPENDENT_REPRODUCTION_ARTIFACT_RECORDED` binds the campaign run and claim identifiers, primary and reproduction identities, method, execution timestamp, input/output digests, and resolved evidence digests. It stores a canonical fingerprint to make retries idempotent and conflicting reuse fail closed.

## Assurance limits

- The event records a registered artifact; it does not independently execute the reproduction.
- Different identifiers are not authenticated identities.
- Matching output digests establish content consistency, not scientific correctness.
- The event is explicitly `RECORDED_UNVERIFIED`.
- No claim status changes, evidence promotion, or TECT-X authorization occur.
- A later independent reviewer must inspect execution provenance and reproduce the result in a separately controlled environment.

## Tests

Cover valid recording, idempotent retries, conflicting content under the same run ID, invalid reproduction payloads, and missing campaign runs.

## Status

Implemented in PR #1044. Completion requires exact-head workflow verification and review.
