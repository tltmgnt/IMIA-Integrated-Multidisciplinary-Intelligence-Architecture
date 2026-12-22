# End-to-End Verified Gap Closure Benchmark

## Objective

Compare baseline and updated topological gap reports and determine whether
claimed gap progress has exact, theorem-bound ledger evidence. The benchmark
separates structural disappearance, explicit VERIFIED obligation status, and
matching evidence records.

## Acceptance conditions

A gap is counted as evidence-backed progress only when the updated TGA report
retains the exact obligation in VERIFIED status and the append-only ledger
contains a VERIFIED record bound to the same problem, statement/version,
gap ID, and obligation ID. The updated ledger must preserve the exact prior
ledger prefix. A gap that disappears without retained verified obligation
context and matching ledger evidence is not accepted as closure.

The report separately counts baseline gaps, updated gaps, verified evidence
associations, unsupported status/disappearance, newly discovered gaps, and
remaining unresolved obligations.

## Interpretation boundary

A positive result means **verified evidence was recorded and requires external
proof review**. The ledger's VERIFIED outcome is a caller-declared assertion;
the benchmark does not authenticate the verifier, inspect the artifact bytes,
run Lean, establish independence, prove proposition equivalence, or establish
the theorem. It preserves `proof_validity=NOT_VERIFIED`,
`theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

## API

- `evaluate_gap_closure_benchmark`: compare two TGA snapshots and two ledger
  snapshots, requiring exact bindings and append-only continuity.
- `validate_gap_closure_benchmark_report`: verify report digest, counts, and
  theorem-state safeguards.

## Validation

The test module includes 20 synthetic test methods for exact binding,
ledger-prefix continuity, status/evidence agreement, deterministic hashing,
tamper rejection, and theorem-state invariants. Test execution and CI status
must be confirmed from repository workflow results.
