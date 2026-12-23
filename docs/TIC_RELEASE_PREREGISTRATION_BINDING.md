# TIC preregistration-bound release tokens

Release tokens are version 2. In addition to the exact candidate, split,
inventory, and protocol digests, the token binds the ledger ID and the SHA-256
of the custodian-signed `access_authorized` event. The authorization event
itself carries the ledger ID and split ID; the evaluation-ledger validator
checks both against the outer ledger envelope.

Before issuing a token, construct the authorization event with
`custodian_id`, `evaluator_id`, `ledger_id`, `split_id`,
`candidate_sha256`, `protocol_version`, `authorized_at`, and the
preregistered metric IDs, then sign its canonical JSON (all fields except
`signature`) using the custodian Ed25519 private key. The release-token
issuer signs the binding payload with distinct custodian and evaluator keys.

The `release_inventory` API now requires the signed authorization event,
ledger ID, frozen split manifest, and locked candidate artifact. It verifies
the custodian signature and event digest; checks the event's ledger, split,
custodian, evaluator, candidate and protocol fields against the token; checks
the authorization time precedes token issuance; and verifies exact split and
candidate bytes before consuming the token.

Version 1 tokens are intentionally rejected. This is a format/security
upgrade: retain prior audit artifacts and create new v2 authorization records
rather than rewriting signed v1 material.

This remains an application-layer gate. The API does not validate a completed
evaluation ledger before release (the completion event necessarily occurs
after release), nor can it prevent direct access to files outside the gateway.
OS/object-store ACLs and independently retained access logs remain mandatory.
