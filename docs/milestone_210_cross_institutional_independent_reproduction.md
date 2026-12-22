# IMIA Milestone 210 — Cross-Institutional Independent Reproduction

## Purpose
Define an auditable protocol for independent institutions to reproduce the same exact mathematical research package and report agreement, disagreement, or inconclusive results.

## Implemented
- Immutable reproduction package binding problem, statement/version, candidate, source, project manifest, toolchain manifest, environment manifest, and expected result digest.
- Signed attestation schema binding the exact package and artifact digests to organization, reviewer, runner, environment, outcome, time, nonce, and key ID.
- Fail-closed attestation evaluation requires injected signature verification, reviewer authorization, and a mandatory durable nonce-consumption callback. Milestone 209 supplies compatible Ed25519 and SQLite adapters; deployments should pass the `TrustServiceBundle.consume_nonce` callback.
- Distinct organization, runner, and environment counts computed only from accepted attestations.
- Explicit cross-institution disagreement and inconclusive blockers.
- Six-problem portfolio coverage and integrity report.

## Important limits
This milestone evaluates attestations; it does not itself launch remote jobs, provision isolated workspaces, sandbox Lean, authenticate institutions, or independently prove that two organizations are operationally independent. The trusted reviewer-authorizer callback must resolve identities and roles through the external trust registry. Distinct runner/environment IDs are signed declarations, not hardware attestation. A valid signature proves key possession, not correctness of the reported execution. Execution must be performed in controlled environments using trusted code. A `REPRODUCED` outcome is a reproducibility signal, not theorem acceptance.

## Acceptance criteria
- Exact artifact and statement binding is mandatory.
- Missing replay-protection callbacks, invalid signatures, unauthorized reviewers, replayed nonces, future attestations, duplicate IDs, insufficient institutions/runners/environments, and divergent results block acceptance.
- Only authenticated, authorized attestations count toward independence thresholds.
- Proof validity remains `NOT_VERIFIED`; theorem resolution remains `NOT_ASSESSED`; claim state is not mutated.

## Validation
26 synthetic tests authored. Execution/CI status must be verified separately; no passing result is asserted by this document.
