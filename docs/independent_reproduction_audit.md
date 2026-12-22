# Milestone 147 — Independent reproduction and benchmark audit

## Purpose

This milestone adds a conservative comparison layer for the benchmark introduced
in Milestone 146. It compares a baseline execution with independently identified
reproduction runs and emits a deterministic audit report.

It does not run Lean, launch isolated environments, authenticate identities,
resolve dependencies, or establish theorem truth. Those operations must be
performed by external orchestration and supplied as observed run records.

## Environment fingerprint

Each run records the SHA-256 digest of the exact source artifact; exact toolchain
name/version mapping (including Lean and runtime versions); exact dependency
name/version mapping (including mathlib and transitive dependencies when the
adapter can provide them); operating-system/platform identifier; and machine
architecture.

The fingerprint is hashed using canonical JSON. A mismatch is surfaced as
ENVIRONMENT_DEPENDENT, not silently accepted as a reproduction.

## Independence and comparison

A reproduction is eligible for comparison only when both its environment ID
and runner ID differ from the baseline. A matching reproduction must also have
the same environment fingerprint, outcome, result SHA-256, and evidence SHA-256.

The default threshold is two distinct reproduction environments. The audit
reports REPRODUCED only when the required number of independent runs match.
One matching run, repeated execution in the same environment, or matching
output under a different toolchain is not enough.

## Statuses

| Status | Meaning |
|---|---|
| REPRODUCED | Required independent runs match baseline and exact fingerprint |
| INSUFFICIENT_INDEPENDENT_RUNS | Too few distinct independent environments |
| INSUFFICIENT_MATCHING_REPRODUCTIONS | Independent environments exist but matching count is below threshold |
| NON_REPRODUCIBLE | Result, evidence, or outcome differs |
| ENVIRONMENT_DEPENDENT | Source/toolchain/dependency/platform fingerprint differs |

## Scoring and report integrity

The report records case count, reproduced case count, failed case count,
environment-dependent case count, per-case reasons, and a SHA-256 report
digest. Validation recomputes aggregate counts and the report digest.

The digest detects accidental or subsequent modification; it is not a digital
signature, trusted timestamp, or proof of origin. Runner IDs and environment
IDs are caller-supplied labels unless an external attestation system
authenticates them.

## Safety boundary

Every run and assessment preserves proof_validity=NOT_VERIFIED and
claim_state_mutated=false. Reproduction is evidence about repeatability of the
supplied execution record, not proof that a theorem is true. Even a REPRODUCED
benchmark case must pass the project's actual formal proof, independent checker,
certificate, and integrity-review requirements before any mathematical claim
can be considered for final human review.

## Running tests

From the repository root:

    python -m unittest tests.test_reproduction_audit

The tests use synthetic observations. They test comparison and safety logic;
they are not Lean executions or mathematical proofs.

## Known limitations / next work

- Environment IDs, runner IDs, toolchain versions, and dependency versions are
  supplied by adapters and are not cryptographically authenticated.
- The module compares exact dependency version maps but does not create lock
  files or prove transitive dependency closure.
- It does not provision separate containers, VMs, machines, or CI runners.
- It does not verify that result/evidence digests were computed from raw Lean
  outputs; adapters must hash the actual immutable artifacts.
- External signatures, trusted timestamps, artifact retention, and an
  independently operated reproduction service remain future work.
