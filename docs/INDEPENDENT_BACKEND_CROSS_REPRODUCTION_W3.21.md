# W3.21 — Independent Execution Backend and Cross-Backend Reproduction

## Implemented capability

W3.21 adds a second bounded-integer solver implementation:
- Primary: existing `imia.workflow.run_problem`, using Cartesian-product enumeration.
- Secondary: `RecursiveEnumerationBackend`, using recursive depth-first assignment traversal.
- Both validate the same declared problem contract and emit a normalized result projection.
- Cross-backend execution checks the problem digest and compares normalized result digests.

The secondary backend is executable in-process and independently implemented at the solver traversal layer. It is not a separate host, organization, trust domain, or empirically independent laboratory. Runtime/platform/environment metadata are declarations supplied by the caller.

## API

`RecursiveEnumerationBackend().execute(problem, max_states=...)` runs the secondary implementation.

`execute_cross_backend_reproduction(..., primary_record=...)` checks the original problem digest, executes the secondary backend, and returns MATCH or DIVERGENCE with explicit review required.

## Assurance limits

- This is cross-implementation computational reproduction, not cross-machine validation.
- Shared input validation and output contract remain common-mode dependencies.
- Matching digests demonstrate matching encoded outputs for this finite problem, not scientific truth.
- No campaign knowledge is promoted and no policy is activated.
- A separate process/container/host adapter, trusted attestation, and empirical replication remain future milestones.
