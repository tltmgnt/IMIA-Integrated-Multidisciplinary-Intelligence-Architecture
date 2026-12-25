# W8.10 — durable research-learning ledger recovery

## Scope

W8.10 adds a validated in-memory reconstruction boundary for the research-learning ledger. The snapshot contains canonical forecast records, outcome records, retained evidence payloads, and priority-review history.

## Restore contract

- The snapshot schema must exactly match the current ledger schema; unknown or missing fields fail closed.
- Forecast IDs and outcome IDs must be unique. Forecast and outcome digests are recomputed.
- Every outcome retains the canonical evidence payload, not only a digest and external reference. Restore recomputes its digest and invokes the configured evidence verifier again. A missing verifier cannot preserve a previously verified outcome as verified.
- Scored SUCCESS/FAILURE outcomes must retain measured information-gain and uncertainty-reduction fields.
- Approval history is inert unless an external approval authority validates every record. The callback must validate the actual approval record against its authoritative state, including signature, approver, request digest, expiry, revocation, and consumption. Returning true is a trust decision delegated to that authority.
- No approval registry, signing key, or consumed approval is reconstructed from a ledger snapshot. Without an approval validator, any snapshot containing priority review history is rejected.
- Approved priority overrides are restored only when the validated review history is continuous and exactly matches the final override map.

## Crash consistency and integration boundary

This change provides a serialization and validation primitive. It does not claim an atomic transaction spanning the event store, artifact store, learning ledger, and approval authority. A caller must persist the ledger snapshot and its event-chain checkpoint under a coordinated transaction or write-ahead protocol before advertising the combined state as committed. Until the orchestrator integrates that protocol, session recovery must treat learning-ledger state as unavailable rather than infer it from events.

## Trust limitations

A matching SHA-256 digest proves consistency with the retained bytes, not source authenticity, measurement validity, or scientific truth. Re-running an evidence verifier proves only the verifier's current decision under its configured trust model. Approval validation must be performed by an authoritative durable approval service; a callback that merely trusts copied snapshot fields is insufficient. Tests establish software behavior, not mathematical correctness of research claims.
