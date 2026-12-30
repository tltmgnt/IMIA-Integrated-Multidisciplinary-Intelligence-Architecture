# FI-011 — Independent verifier disagreement

## Contract

The comparison adapter accepts two provenance-bearing verifier records and
compares them only when they identify the same input bytes and distinct
verifier and implementation identifiers.

Each record retains:
- verifier and implementation identifiers and version;
- verdict (ACCEPT, REJECT, or INCONCLUSIVE);
- SHA-256 digest of the input and verifier result;
- run identifier and source commit.

The comparison report retains both original records and a digest of each
canonicalized record. If verdicts conflict, the disposition is
`QUARANTINE_ESCALATE`. Neither result is discarded, overwritten, averaged,
or selected by majority vote.

## Fail-closed cases

- Invalid or incomplete evidence records: `BLOCKED`.
- Different input digests: `INCOMPARABLE_INPUTS` / `BLOCKED`.
- Shared verifier or implementation identity: `INDEPENDENCE_NOT_ESTABLISHED` / `BLOCKED`.
- Different verdicts on the same input: `VERIFIER_DISAGREEMENT` / `QUARANTINE_ESCALATE`.
- Matching verdicts: `REVIEW_REQUIRED`, not verified.

## Assurance boundary

This is a deterministic comparison of caller-supplied records. It does not
execute either verifier, authenticate identities or signatures, prove that
implementations are genuinely independent, or establish the correctness of
either verdict. Run identifiers and commit strings are provenance fields, not
cryptographic attestations. The record digests detect later record changes
only when compared against a separately retained trusted digest.

Disagreement requires preserving both reports, quarantining the associated
claim/evidence from promotion, minimizing the common input, and escalating to
an independently governed adjudication. Agreement is not a proof.
