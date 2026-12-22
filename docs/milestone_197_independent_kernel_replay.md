# IMIA Milestone 197 — Independent Kernel Replay

## Purpose

Add an execution-backed Lean replay path with authenticated receipts bound to
the exact statement, candidate, source, project manifest, toolchain manifest,
command, executable, runner, organization, environment, and replay nonce.

## Execution

`execute_replay` verifies supplied source/project/toolchain bytes against
registered SHA-256 values, locates the configured executable, hashes its
binary, writes the exact source plus a `#print axioms <theorem>` command to a
temporary Lean file, and executes the configured command in the project
directory with a bounded timeout. It captures exit status and stdout/stderr
digests, then HMAC-signs the receipt.

A nonzero exit or timeout is not accepted. The appended declaration query
requires Lean to resolve the named theorem in the checked file. The source
digest in the receipt remains the digest of the original supplied source.

## Independent replay assessment

The portfolio assessment requires at least two distinct replay IDs and nonces,
runner IDs, declared organizations, and environment IDs. It verifies the HMAC
against verifier-configured keys and checks exact request/receipt bindings.
The positive result is
`SIGNED_REPLAY_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_KERNEL_AND_PROOF_REVIEW`.

## Security limits

- The subprocess is **not sandboxed**; execute only reviewed trusted projects.
  Untrusted candidates require an external hardened sandbox and resource limits.
- HMAC proves possession of a shared key, not real-world identity, competence,
  non-collusion, or independent organizational control.
- Environment and toolchain manifests are supplied by the caller. The selected
  executable is hashed, but host state is not hardware-attested.
- A successful Lean invocation checks the encoded declaration in the supplied
  environment. It does not establish equivalence with the intended Millennium
  Problem statement or prove the mathematical result is correct.
- Independent reviewers and final mathematical certification remain required.

## Proof-state safeguards

All reports preserve `proof_validity=NOT_VERIFIED`,
`theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.
No Millennium Problem is declared solved.

## Tests

19 synthetic tests cover receipt authentication, failure/timeout handling,
exact statement/source binding, replay uniqueness, declared runner/organization/
environment diversity, solved-problem exclusion, and report integrity. These
tests do not execute a real Lean kernel; actual replay must run in a configured
trusted environment.
