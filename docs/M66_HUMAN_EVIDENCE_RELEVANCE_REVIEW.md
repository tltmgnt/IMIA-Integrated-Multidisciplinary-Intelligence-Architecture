# M66 — Human Evidence-Relevance Review

## Objective

M65 verifies that declared evidence identifiers resolve to valid registry records.
It does not determine whether those records are relevant to a proposed
cross-domain correspondence. M66 adds a structured, reviewer-authored relevance
assessment bound to the exact M64 mapping digest and M65 evidence snapshot.

## Review contract

Each review must identify:
- mapping ID and mapping digest;
- M65 evidence snapshot digest;
- evidence ID and native record digest;
- verdict: `RELEVANT`, `NOT_RELEVANT`, or `UNCERTAIN`;
- reviewer ID, ISO-8601 review timestamp, and rationale.

All resolved evidence records require exactly one review. Duplicate, missing,
unrecognized, malformed, or stale/mismatched reviews fail closed.

## Result semantics

A complete review produces `UNDER_REVIEW`, never `SUPPORTED`.
The aggregate outcome distinguishes all-relevant, all-not-relevant,
all-uncertain, and mixed reviews. Negative and uncertain findings remain visible.
The implementation does not authenticate reviewer identity, judge rationale
quality, infer logical entailment, or determine whether evidence proves a claim.

## Assurance boundary

- A `RELEVANT` verdict means only that a reviewer asserts pertinence.
- Pertinence is not evidentiary sufficiency or logical support.
- Reviewer assertions are not independent reproduction.
- No cross-domain equivalence, reduction, theorem, or scientific discovery is
  established by this workflow.
- Synthetic fixtures are test data, not scientific evidence.

## Acceptance criteria

1. Review records bind to the exact mapping and evidence snapshot digests.
2. Every resolved evidence record has exactly one review.
3. Missing, duplicate, stale, malformed, or out-of-snapshot reviews block.
4. Mixed and negative verdicts are retained without being hidden by aggregation.
5. Complete reviews remain `UNDER_REVIEW`; support/equivalence/proof flags remain false.
