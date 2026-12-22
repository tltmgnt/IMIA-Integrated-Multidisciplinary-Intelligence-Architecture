# Milestone 111: authenticated replay composition

Construct a content-addressed binding of the replayed execution manifest and
candidate dependency binding. Evaluate a caller-supplied execution statement
against this binding's digest and the caller's trusted policy and authenticator.
The candidate record digest must match the independently expected identity.

A producer must construct the binding before signing the statement. This
module verifies an existing attestation; it does not generate signatures or
manage keys. The caller must ensure that the trusted producer actually ran
Lean and obtained the graph from the same execution. Matching hashes alone
cannot establish that fact. Project and toolchain digests remain caller supplied.
No proof validity is assessed. Tests mock the authentication boundary; real
Lean integration, signing and environment verification remain outstanding.
