# G6 dependency provenance gate

The gate replays candidate graph binding and checks an execution attestation
whose expected result digest is the binding digest. The caller must supply
trusted policy, expected candidate and theorem digests, environment identity,
and an authenticator backed by independently controlled trust roots.

An accepted result means the supplied attestation passed the configured policy.
It does not mean Lean ran in this process, that the producer is trustworthy
without the caller's trust configuration, or that the theorem is valid.
The graph completeness flag is reported, not independently certified. The
underlying collector and exporter must still be validated against real Lean
output. No claim is promoted.

## Remaining work
- Execute the exporter and candidate in a pinned, controlled Lean environment.
- Bind source, toolchain, imports and export artifacts to the same execution.
- Authenticate the resulting statement at the trusted producer.
- Exercise the gate with real Lean and tampered or mismatched artifacts.

Unit tests use mocks for gate boundaries; they do not replace integration tests.
