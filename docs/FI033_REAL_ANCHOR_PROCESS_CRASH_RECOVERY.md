# FI-033 — Real-anchor recovery after process termination

## Objective

Extend FI-032's real SQLite anchor retry test from an in-process injected
exception to an actual worker-process termination at the external-anchor /
local-policy commit boundary.

## Scenario

1. Generate an Ed25519-signed policy snapshot and persist only its public key
   and signed snapshot for child-process replay.
2. A child process invokes the production acceptance orchestration with the
   real FI-025 SQLite anchor.
3. After the external anchor CAS succeeds, replace the local-commit call with
   an immediate process exit. The process exits with the test's sentinel code
   before local policy state is committed.
4. The parent opens fresh adapter/state objects and verifies that the external
   anchor holds the exact target while local state remains at its predecessor.
5. A second, fresh process retries the identical signed snapshot through the
   unmodified production orchestration.
6. The parent verifies that both stores converge to the exact target.

## Evidence and limits

This is a subprocess integration test on the CI host using the actual SQLite
adapter and acceptance orchestration. It demonstrates recovery after process
termination at the injected boundary, not power loss, kernel crash, storage
controller failure, filesystem corruption, or privileged database rollback.
The same host and adapter implementation are used; this is not independent
implementation reproduction, a formal proof, or production anchor attestation.
