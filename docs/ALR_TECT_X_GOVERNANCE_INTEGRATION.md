# ALR-05 — TECT-X governance receipt integration

## Purpose and authority

This adapter records a provenance-bound receipt for a TECT-X transition that has already been accepted by the upstream TECT-X lifecycle. It binds the transition ID, claim, prior/next state, source TECT event digest, registry snapshot digest, repository commit, approval identity, approval digest, and reviewer into the existing ResearchEventStore hash chain.

TECT-X remains the sole transition authority. ALR does not approve, reject, execute, or promote a claim-state transition. A receipt is an audit record, not an authorization token and not evidence that a scientific claim is true.

## Enforced contract

- Exact transition and approval object shapes; unknown and missing fields fail closed.
- Lowercase SHA-256 digest validation and 40/64-character lowercase Git commit SHA validation.
- Recognized TECT-X states and rejection of no-op transitions.
- Approval decision must be exactly APPROVED and its transition digest must bind the canonical complete transition.
- Requester/reviewer self-approval is rejected.
- Exact retries are idempotent only when transition, approval digest, and reviewer all match. Reuse of a transition ID with changed bindings is a collision.
- Concurrent append conflicts are re-read against the verified event chain; only an exact concurrently committed receipt is treated as idempotent.
- Event-store append remains append-only and hash chained; storage errors fail closed and do not trigger destructive recovery.

## Eventuality matrix

| Event | Handling | Test |
|---|---|---|
| Valid approved transition | Append receipt, verify chain | approved receipt |
| Missing/unexpected fields | Reject before write | malformed field tests |
| Unknown/non-string states | Reject before write | state boundary tests |
| Invalid commit/digest | Reject before write | digest and commit tests |
| Unapproved decision | Reject before write | unapproved test |
| Self-approval | Reject before write | self-approval test |
| Approval binds different transition | Reject before write | binding test |
| Exact retry | Return ALREADY_RECORDED | retry test |
| Same ID, changed transition or approval | Reject collision | collision test |
| Different transition ID | Append a distinct event | distinct receipt test |
| Concurrent identical append | Re-read; accept only exact stored receipt | concurrent stress coverage pending |
| SQLite/storage interruption | Propagate failure; retain append-only history | store-level fault injection pending |
| Invalid pre-existing hash chain | read_events rejects; no mutation | inherited ResearchEventStore tests |
| Identity spoofing / forged approval | Not authenticated by this adapter; upstream trust boundary | upstream authentication required |
| Unknown event types / schema evolution | Fail closed on local contract; version migration not implemented | pending |

## Verification boundaries

- The approval object must be authenticated by the existing governed approval process before it is passed here. This adapter validates its binding fields but does not cryptographically authenticate an approver or reviewer.
- The source TECT event and registry snapshot are digest-bound, but their external origin is not authenticated by this adapter.
- A valid event hash chain establishes storage consistency, not source authenticity, authorization correctness, or scientific truth.
- ALR records a receipt only. It does not promote evidence or establish truth.
- Human governance review remains mandatory.

Run:

    python -m pytest -q tests/test_alr_tect_governance.py
    ruff check src/imia/alr_tect_governance.py tests/test_alr_tect_governance.py
