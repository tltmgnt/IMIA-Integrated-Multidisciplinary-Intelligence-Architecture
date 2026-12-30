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

The IDs below are local to ALR-05 and are not mappings to the canonical E001–E160 taxonomy.

| ID | Event / trigger | Expected handling and disposition | Executable evidence | Status at current head |
|---|---|---|---|---|
| ALR05-E001 | Valid approved transition | Append one receipt and verify chain; RECORDED | approved receipt test | NOT_TESTED |
| ALR05-E002 | Missing or unexpected transition/approval fields | Reject before write; INVALID | malformed-shape tests | NOT_TESTED |
| ALR05-E003 | Unknown, non-string, or no-op state | Reject before write; INVALID | state boundary tests | NOT_TESTED |
| ALR05-E004 | Invalid commit SHA or digest | Reject before write; INVALID | digest/commit tests | NOT_TESTED |
| ALR05-E005 | Missing or non-APPROVED decision | Reject before write; BLOCKED | unapproved decision test | NOT_TESTED |
| ALR05-E006 | Approver equals reviewer | Reject before write; BLOCKED | self-approval test | NOT_TESTED |
| ALR05-E007 | Approval digest does not bind exact transition | Reject before write; DISPUTED | transition binding test | NOT_TESTED |
| ALR05-E008 | Exact retry | Return ALREADY_RECORDED; no second append | retry test | NOT_TESTED |
| ALR05-E009 | Reused transition ID with changed binding | Reject collision; DISPUTED | changed approval/transition tests | NOT_TESTED |
| ALR05-E010 | Concurrent identical append wins between read and write | Re-read verified chain; return ALREADY_RECORDED only for exact single receipt | simulated concurrent append test | NOT_TESTED |
| ALR05-E011 | Durable append fails | Propagate failure; no success receipt; retry only after store health is restored | append failure injection | NOT_TESTED |
| ALR05-E012 | Append commits but post-append verification is interrupted | Preserve committed event; retry resolves to ALREADY_RECORDED | post-append verification interruption test | NOT_TESTED |
| ALR05-E013 | Existing event chain is corrupt | Refuse read/append; operator-led read-only reconciliation | inherited ResearchEventStore integrity tests | NOT_TESTED in this PR |
| ALR05-E014 | Forged identity or untrusted source digest | Upstream identity/provenance authority required | no local test establishes identity authenticity | NOT_IMPLEMENTED |
| ALR05-E015 | Unknown schema version / migration | Fail closed; migration requires separately versioned review | no migration implementation | NOT_IMPLEMENTED |
| ALR05-E016 | Multiple receipts share one transition ID | Reject duplicate-history integrity conflict | duplicate-receipt helper test | NOT_TESTED |
| ALR05-E017 | Non-canonical JSON, NaN/Infinity, unsupported nested values | Reject during canonical digest; no write | canonical finite JSON contract | NOT_TESTED |
| ALR05-E018 | SQLite busy/timeout, interruption, resource exhaustion | Propagate storage error; preserve prior committed chain | store-level timeout/fault injection pending | NOT_TESTED |

NOT_TESTED is not PASS. Documentation presence does not establish executable coverage. The adapter records a transition only after upstream TECT-X authorization; it does not define TECT-X state transitions.

## Six-dimension coverage snapshot

The catalog currently records 18 applicable local eventualities. At the latest authored revision, no exact-head workflow has completed, so each dimension has zero verified events; this is not a claim that no implementation exists.

| Dimension | Verified / applicable | Status |
|---|---:|---|
| Detection | 0 / 18 | NOT_TESTED |
| Classification | 0 / 18 | NOT_TESTED |
| Handling | 0 / 18 | NOT_TESTED |
| Evidence persistence | 0 / 18 | NOT_TESTED |
| Recovery | 0 / 18 | NOT_TESTED |
| Governance | 0 / 18 | NOT_TESTED |

ALR05-E014 and E015 are explicitly NOT_IMPLEMENTED. ALR05-E018 storage timeout/resource-exhaustion injection remains NOT_TESTED. E013 depends on the existing ResearchEventStore integrity contract and requires exact-head integration evidence. No multiplicative coverage score is reported while required dimensions are unverified.

## Verification boundaries

- The approval object must be authenticated by the existing governed approval process before it is passed here. This adapter validates its binding fields but does not cryptographically authenticate an approver or reviewer.
- The source TECT event and registry snapshot are digest-bound, but their external origin is not authenticated by this adapter.
- A valid event hash chain establishes storage consistency, not source authenticity, authorization correctness, or scientific truth.
- ALR records a receipt only. It does not promote evidence or establish truth.
- Human governance review remains mandatory.

Run:

    python -m pytest -q tests/test_alr_tect_governance.py
    ruff check src/imia/alr_tect_governance.py tests/test_alr_tect_governance.py
