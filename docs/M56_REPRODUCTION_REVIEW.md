# M56 — Scientific Reproduction Review Ω

M56 adds a review gate on top of M55 candidate reproduction. A review must
refer to the same manifest, name a reviewer distinct from the run operators,
confirm evidence review and independence, and explicitly approve. Rejection
and revocation block acceptance. The result is REVIEWED_CANDIDATE, not an
independently authenticated or assured scientific claim.

## Workflow

1. Supply the manifest and run records to M55.
2. Obtain a separate scientific review of the actual evidence.
3. Record the review against the manifest ID.
4. Re-evaluate the gate when evidence is revoked or changed.

## Trust boundary

The module consumes caller-supplied records. It does not authenticate identities,
verify signatures, retrieve artifact bytes, establish actual independence, or
persist review and revocation records. Those capabilities require separate
trusted infrastructure and validation. Distinct names alone are insufficient.
No automatic promotion to independently reproduced or assured is performed.

## Validation

Run `python -m pytest tests/test_m56_reproduction_review.py` and repository CI.
Tests cover review approval, missing review, conflicting identity, rejection,
and revocation. CI and independent reproduction remain unconfirmed.
