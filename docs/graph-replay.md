# Graph-wide independent replay

The replay gate composes the existing integrity gate with replay of each
reachable obligation. A nonempty set of audits, a ready evidence graph,
and successful replay for every audit are required. Missing bindings,
runs or audits block readiness. Unreachable entries are not replayed.

The caller supplies independently reviewed identity bindings, a trusted
Lean executable and environment, and an authenticated evidence policy.
This is not a sandbox; never execute untrusted Lean source. Replay in the
same environment does not establish independent organizational attestation.
The helper compares exact serialized results and can reject benign differences.

Tests mock the underlying gate and replay. Real Lean integration, environment
attestation and end-to-end validation remain outstanding. Review readiness
is not mathematical proof validity (NOT_ASSESSED).
