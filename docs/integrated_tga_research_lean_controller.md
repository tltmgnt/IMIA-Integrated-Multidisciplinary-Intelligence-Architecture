# Integrated TGA–Research–Lean Feedback Controller

## Objective

Milestone 191 connects the topological gap planner and append-only verification
ledger through an exact-binding feedback controller. It turns declared gaps
into ranked research actions, reconciles supplied execution receipts, and
preserves accepted evidence in the ledger.

## Cycle

1. Validate current and target mathematical states and their exact theorem
   identity/version/digest.
2. Run the existing TGA gap evaluator and obtain gap obligations and ranked
   caller-supplied actions.
3. Reconcile each execution receipt against the selected action, exact gap,
   obligation, problem, statement version, and statement digest.
4. Reject mismatched receipts; append matching evidence records using the
   existing ledger's hash-chain and validation rules.
5. Emit a digest-bound cycle report with ledger-before/after tips, per-receipt
   dispositions, and explicit next-step routing.

## Critical trust boundary

A receipt with outcome VERIFIED and a report digest is still a caller-declared
verification assertion. The controller records it as
VERIFIED_ASSERTION_RECORDED_REQUIRES_EXTERNAL_VALIDATION. It does not treat
that label as authenticated, does not change obligation status, does not
reduce TGA gaps, and does not claim proof validity. External validation must
authenticate and inspect the report/artifact and establish exact semantic
and kernel bindings before a later milestone can authorize gap closure.

Negative, contradictory, inconclusive, and rejected outcomes are retained as
evidence rather than discarded. Exact-binding failures are rejected before
ledger append.

## API

- `ResearchExecutionReceipt`: immutable, theorem/gap/obligation/action-bound
  execution receipt.
- `run_research_feedback_cycle(...)`: returns the TGA report, cycle report,
  and a new immutable ledger snapshot.
- `validate_feedback_cycle(...)`: recomputes cycle digest and checks report
  and ledger-tip bindings.
- `ledger_tip(...)`: returns the current chain tip (or genesis hash).

## Safeguards and limitations

The controller does not launch agents, execute experiments, invoke Lean,
authenticate callback identities, fetch verifier reports, or independently
validate evidence. The ranked actions are planning proposals only. JSON ledger
persistence and concurrency control remain deployment responsibilities.
Every cycle preserves `proof_validity=NOT_VERIFIED`,
`theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

## Validation

The accompanying tests are synthetic unit tests for bindings, receipt
reconciliation, ledger integration, tampering, and conservative state
transitions. Their presence is not evidence that the tests or CI have run.
