# ALR-05 — TECT-X governance integration

This adapter records a provenance-bound receipt for a TECT-X transition that has
already been accepted by the upstream TECT-X lifecycle. It binds the transition
ID, claim, prior/next state, source TECT event digest, registry snapshot digest,
repository commit, approval identity, and approval digest into the existing
ResearchEventStore hash chain.

The adapter is intentionally not a second governance controller. It does not
approve, reject, or perform a claim-state transition. It rejects absent or
non-approved decisions, rejects requester/reviewer self-approval, and supports
idempotent retries for the same transition ID and digest.

## Boundaries

- The upstream TECT-X lifecycle remains the sole transition authority.
- The approval object must be authenticated and issued by the existing governed
  approval process before it is passed here; this adapter validates its binding
  fields but does not cryptographically authenticate an approver.
- ALR records a receipt only. It does not promote evidence or establish truth.
- Exact-head CI and independent clean-checkout reproduction remain required.

Run pytest tests/test_alr_tect_governance.py.
