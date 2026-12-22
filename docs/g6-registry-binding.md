# G6 execution-to-registry binding

The adapter in imia.g6_registry_binding attaches a candidate execution
envelope to an existing claim using its exact target ID and proposition text.
It verifies the envelope digest and returns a new registry, leaving claim
statuses unchanged. Duplicate identical records are idempotent. Accepted,
rejected and timed-out executions remain distinct.

This is an integrity and identity check, not an authenticated attestation.
A matching text field does not establish semantic correspondence with the
Lean declaration. A successful Lean run does not establish the target claim
without independent statement and axiom review. No proof is promoted and no
Millennium Problem is claimed solved.
