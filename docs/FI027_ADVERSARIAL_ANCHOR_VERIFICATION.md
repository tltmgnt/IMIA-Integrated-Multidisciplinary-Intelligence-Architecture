# FI-027 — Adversarial anchor authorization and fault-injection tests

## Objective

FI-027 adds deterministic adversarial tests around the FI-026 authorization
facade and its FI-024 monotonic-anchor adapter boundary. The tests exercise
credential rotation, live scope/root grant changes, adapter outages, CAS
conflicts, and defensive copying of the initial credential mapping.

## Threat cases covered

- Credential rotation invalidates previously issued capabilities.
- Removing the `advance` scope blocks a previously issued capability before
  the underlying adapter is called.
- Removing a root grant blocks a previously issued capability before the
  underlying adapter is called.
- Read and compare-and-swap adapter exceptions propagate; the facade does not
  fabricate a head or report a successful advance.
- A false compare-and-swap result remains a conflict result.
- Mutating the caller's original credential mapping after registry creation
  does not mutate the registry's copied mapping.

## Verification boundary

These are deterministic unit-level fault-injection tests, not independent
penetration testing or proof of adapter durability. The tests do not establish
protection against arbitrary code execution in the host process, compromised
credentials, filesystem rollback, privileged host administrators, malicious
hardware, network attacks, or distributed split-brain. The production security
claim remains blocked pending an independently controlled service boundary,
rollback-resistant anchor, and independent reproduction.

The authorization registry's credential map is intentionally mutable through
its internal implementation for these in-process rotation/revocation tests.
Production callers should use the documented public revocation/rotation
operations and must not expose internal registry state.
