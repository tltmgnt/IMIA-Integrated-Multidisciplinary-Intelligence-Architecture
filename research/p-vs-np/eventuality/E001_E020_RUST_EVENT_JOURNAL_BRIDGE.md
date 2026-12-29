# E001-E020 Rust EventJournal Bridge — Module 13

## Scope

The assurance crate exposes a Rust-native adapter that recomputes an E001-E020
InputAssessment from the original DIMACS bytes and supplied
InputIntegrityExpectations before writing any lifecycle record. A forged or
stale assessment is rejected before the journal root is created.

Each (event ID, input SHA-256) pair receives a separate journal because the
existing EventJournal models one event's linear lifecycle. Each journal has a
CREATED record followed by INPUT_VALIDATED for parseable input or INVALID for
rejected input. Persistence is resumable and idempotent: a complete matching
pair is accepted on retry, while conflicting or malformed history fails closed.

Candidate evidence is content-addressed in the lifecycle journal. The complete
report and evidence strings must still be persisted by the existing
ResearchEventStore adapter. The digest reference is not proof that evidence has
been resolved in CampaignEvidenceRegistry.

## Authority boundaries

- Classification remains a candidate observation.
- VerificationStatus and GovernanceDecision remain PENDING.
- No evidence is promoted, no claim state is changed, and no TECT-X transition
  is authorized or invoked.
- No six-dimensional registry coverage is promoted.
- The bridge complements rather than replaces ResearchEventStore.

## Tests authored

Tests cover exact Rust reclassification, successful lifecycle persistence,
rejected-input INVALID disposition, forged-assessment rejection before writes,
invalid commit rejection, idempotent retry, and fail-closed corrupt history.

## Verification status

NOT RUN on this source revision. No Cargo, Clippy, or independent clean-room
reproduction result is claimed. Module 13 remains IN PROGRESS. Acceptance
requires formatting, all-target tests, Clippy with warnings denied, existing
workflow checks, and independent reproduction on the exact PR head.
