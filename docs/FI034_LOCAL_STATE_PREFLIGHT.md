# FI-034 — Preflight local policy state before anchor advancement

## Root cause

The FI-024 orchestration advanced the external monotonic anchor before reading
and validating the local policy head. If local state had been deleted, restored,
or otherwise diverged from the expected predecessor, the function could advance
the independent anchor and only then reject the local commit. That leaves the
two stores further apart and can prevent normal recovery.

## Change

The orchestration now reads the local head and requires it to be either the
expected predecessor or the exact retry target **before** calling the external
anchor compare-and-swap. Any other local head fails closed without mutating the
anchor. The existing exact-retry path remains available when the anchor already
contains the target and local state is still at its predecessor.

## Regression evidence

The FI-034 integration test uses the real SQLite host anchor. It first accepts
sequence one, then attempts sequence two against a separate empty local
database representing a restored-to-genesis local store. The operation must
reject before anchor advancement, and the test checks that the anchor remains
at the exact sequence-one head.

## Limits

This is a bounded same-host integration test. It does not establish privileged
rollback resistance for the SQLite anchor, power-loss durability, independent
implementation reproduction, formal proof, or production anchor attestation.
