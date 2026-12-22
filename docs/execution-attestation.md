# Execution attestation adapter

ExecutionStatement serializes provenance, declared assumption graph, result digest and outcome deterministically. evaluate_attestation requires an external trusted verifier callback to authenticate the exact serialized bytes, then applies the evidence policy and checks the expected result digest. Exceptions and missing attestations fail closed.

The callback is a trust boundary: production callers must provide an independently controlled verifier, trusted keys and an appropriate attestation format. The test verifier is a stub, not a signature implementation. Expected digests and policy must come from trusted sources. The adapter does not execute Lean, extract actual assumptions, establish runner independence or prove a theorem. It does not yet integrate with G6 replay or promote claim status.

Next: bind the actual replay artifact and extracted assumption graph to an authenticated statement and integrate the gate into G6 review.
