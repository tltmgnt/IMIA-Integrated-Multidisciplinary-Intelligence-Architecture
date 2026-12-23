# M60 — Scientific Evidence Reproduction Engine Ω

## Purpose
M60 adds a controlled execution layer to the M58/M59 evidence records. A caller
provides the experiment executor and exact input bytes. The engine verifies the
input digest, invokes the executor for a bounded number of replicates, hashes
each output, records matches, mismatches, and exceptions, and optionally links
experiment/output nodes into the M59 provenance graph.

## API
`EvidenceReproductionEngine(path).reproduce(manifest, input_bytes, executor, ...)`

The manifest requires `claim`, `scope`, `input_digest`, and
`expected_output_digest`. The executor contract is
`executor(input_bytes, manifest) -> bytes`. Replicates are bounded from 1 to
100. The engine does not interpret command strings or execute a shell.

## Acceptance behavior
- Input digest mismatch is rejected before execution.
- Every completed attempt is persisted as an append-only record.
- Exact output digest matches are marked `MATCH`; different outputs are
  `MISMATCH`; executor exceptions are retained as `FAILED`.
- Results survive reopening the SQLite database.
- Optional M59 integration records experiment and output-artifact nodes in a
  supplied existing session.
- Existing registry status is read for reporting only. M60 does not call
  `submit`, change claim status, or convert a matching digest into proof.
- Only a fully matching set of requested replicates recommends
  `SUBMIT_FOR_INDEPENDENT_REVIEW`; all other outcomes say `DO_NOT_PROMOTE`.

## Limitations
A digest match establishes byte equality against the manifest's expected
output, not scientific correctness. The engine does not authenticate executor,
operator, reviewer, runtime, hardware, or input acquisition. Independent
reproduction requires a separately controlled executor/environment and
independent review. M60 is an execution/evidence-recording prototype, not a
general scientific discovery engine or formal proof system.
