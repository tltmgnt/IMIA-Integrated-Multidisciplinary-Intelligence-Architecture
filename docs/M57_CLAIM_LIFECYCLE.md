# M57 — Scientific Claim Lifecycle & Evidence-Bound Promotion Ω

The in-memory Registry registers immutable claim identities, manifest IDs and
dependencies. Dependencies must be registered first, preventing cycles.
Submit a manifest, run records and review to evaluate the M55/M56 gates.
A reviewed candidate is promoted only if every dependency is also a reviewed
candidate. Revocation reevaluates all claims in dependency order.

## States

- PROPOSED: no evidence submitted.
- UNDER_REVIEW: evidence does not pass the review gate.
- REVIEWED_CANDIDATE: review gate and dependency checks passed.
- BLOCKED: a dependency is not a reviewed candidate.
- REVOKED: the claim manifest or supporting evidence is revoked.

Decision history records sequential versions when status or reason changes.
Submission snapshots evidence; subsequent caller mutations do not alter it.
A new submission replaces current evidence, not the prior decision history.
Revocations are monotonic for the lifetime of the registry.

## Limitations

This is an in-memory workflow, not a durable registry or an authenticated
scientific knowledge base. It relies on caller-supplied records and revocations;
no independent execution, signature verification, or actual identity validation
is performed. History records decisions, not complete historical evidence.
No claim is promoted to independently reproduced or assured. Dependency
blocking is not a finding that a claim is false.

## Validation

Run `python -m pytest tests/test_m57_claim_lifecycle.py` and repository CI.
Tests cover dependency ordering, promotion, cascading blocking, revocation,
manifest mismatch, version history and evidence snapshots. CI is unconfirmed.
