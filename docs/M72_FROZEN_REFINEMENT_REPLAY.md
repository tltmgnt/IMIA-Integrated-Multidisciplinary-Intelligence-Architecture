# M72 — Frozen-Input Refinement Replay

## Purpose

M72 adds a replay harness for M71 content-addressed finite-resolution evidence receipts. It re-executes caller-supplied frozen JSON inputs and compares each new output digest with the output digest recorded in the receipt.

## Contract

`replay_refinement_evidence(receipt, input_snapshots, runner, runner_id, runner_source_sha256, runtime_id)`:

1. Validates the M71 receipt schema and diagnostic-only assurance fields.
2. Requires one supplied input snapshot per recorded execution.
3. Recomputes each input SHA-256 digest and refuses to execute a snapshot whose digest differs.
4. Gives the runner a deep copy of each validated input.
5. Canonicalizes and hashes each output, comparing it with the receipt's expected output digest.
6. Records per-resolution `REPLAY_MATCH`, `REPLAY_MISMATCH`, or `INCONCLUSIVE` outcomes.

The aggregate outcome is `REPLAY_MISMATCH` if any output differs, otherwise `INCONCLUSIVE` if any execution cannot be checked, otherwise `REPLAY_MATCH`.

## Assurance boundary

- `REPLAY_MATCH` means only that output hashes matched for the supplied frozen inputs in this replay execution.
- Runner ID, source digest, and runtime ID are caller-supplied labels; they are not authenticated attestations.
- A same-harness replay is not an independent reproduction.
- Replay does not prove implementation correctness, numerical stability, convergence, an error bound, or any open mathematical conjecture.
- The result always sets `independent_reproduction=false`, `claim_promotion=false`, `convergence_claim=false`, and `error_bound=null`.
- External independence review and separately controlled reproductions remain necessary.

## Tests

Tests cover matching replay, changed output, input digest drift, runner exceptions, non-JSON outputs, malformed receipt gates, invalid source digests, and runner input mutation isolation.
