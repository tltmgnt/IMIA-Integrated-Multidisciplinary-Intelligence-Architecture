# Milestone 157 — Independent Kernel Replay and Proof Artifact Verification

## Objective

Re-run the exact registered Lean source through a separately identified runner
and preserve a deterministic, append-only replay record.

## Workflow

1. Require the exact source bytes; SHA-256 must equal the registered statement
   artifact digest.
2. Re-verify the original HMAC attestation against the exact statement and
   candidate execution record.
3. Require an explicitly injected independent replay runner.
4. Compare runner identity, statement/source digests, Lean version, kernel
   version, kernel binary digest, project manifest digest, theorem label, and
   kernel outcome.
5. Preserve confirmed, rejected, mismatched, and inconclusive replay outcomes
   in an append-only registry with deterministic record digests.

## Statuses

- `INDEPENDENT_REPLAY_CONFIRMED`: a distinct runner returned a matching
  kernel-accepted outcome for the exact source and declared toolchain.
- `REPLAY_REJECTED`: the independent kernel did not accept the theorem.
- `REPLAY_MISMATCH`: the independent result conflicts with the original
  attestation or its declared bindings.
- `REPLAY_INCONCLUSIVE`: timeout, runner error, or incomplete result.

## Trust boundary

The module does not launch Lean, provision a sandbox, authenticate the replay
runner, measure its environment, inspect proof terms, or establish that the
runner is genuinely independent. The injected runner must actually retrieve
and execute the supplied bytes using a separately controlled Lean installation.
Matching declared digests are evidence bindings, not hardware-backed
measurements. The theorem name is recorded as a runner-supplied label; this
module does not parse Lean source to validate declaration identity.

A confirmed replay is reproducible execution evidence, not an automatic proof
acceptance. `proof_validity=NOT_VERIFIED`; `claim_state_mutated=false`.
Tests use synthetic statements and injected fake runners only.
