# FI-027 — Atomic authorization, anchor operations, and revocation

## Gap

FI-026 revalidated credentials before delegating to the anchor, but the
authorization check and delegated operation were not one atomic critical
section. A concurrent revocation could therefore race with an operation that
had already passed its authorization check.

## Change

The authorization registry now owns a re-entrant lock. Capability reads and
compare-and-swap calls hold that lock across both authorization and the
underlying anchor operation. Revocation uses the same lock. Therefore, a
revocation waits for an already-running protected operation to finish, and
subsequent operations fail closed. Concurrent revocations are idempotent.

## Verification scope

The targeted FI-027 workflow runs FI-027 race tests together with FI-026,
FI-025, FI-024, and FI-023 regression tests, followed by Ruff.

## Limits

This is an in-process serialization guarantee. It does not coordinate separate
processes or hosts, does not provide a distributed revocation service, and
does not strengthen FI-025's SQLite rollback resistance. A hung anchor call
can delay revocation while the critical section is held. Production acceptance
still requires independently protected monotonic storage, a secured host
service boundary, and independent reproduction.
