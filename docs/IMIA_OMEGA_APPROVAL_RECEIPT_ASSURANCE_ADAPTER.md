# Module 14.16 → UARE-Ω Cryptographic Receipt Adapter

**Status:** Implementation proposal; verification pending.

## Design

`verify_durable_approval_receipt` accepts a configured
`DurableApprovalConsumptionGuard` and approval identifier. It delegates to
the guard's explicit `verify_lookup` outcome, which performs SQLite integrity
checking and, when configured, validates the receipt HMAC using the
host-provisioned key and exact key ID.

The guard returns an explicit status, verification method, receipt version, and key ID after verification. Receipt mappings are exposed as immutable views. The adapter never accepts, returns, logs, or serializes key bytes. A
non-secret capability property indicates whether HMAC authentication is
configured; it does not itself prove a receipt is valid.

## Result states

- `AUTHENTICATED`: authoritative lookup succeeded and HMAC mode was enabled.
- `UNAUTHENTICATED`: a receipt was read in legacy mode without host HMAC.
- `NOT_PRESENT`: integrity-checked lookup completed and found no row.
- `VERIFICATION_FAILED`: storage, integrity, key-ID, or HMAC verification
  raised a database-level verification error.

Errors are fail-closed. This adapter is read-only.

## UARE integration

UARE accepts the typed adapter result and records its approval ID, status, and
detail. When supplied, this typed result overrides a caller-provided status
string. The report still does not authorize actions, promote claims, or infer
scientific validity. Receipt authentication establishes integrity/authenticity
under the configured shared-secret trust boundary only.

## Hardening added

- The guard now returns an explicit `ReceiptLookupVerification` outcome rather than requiring the adapter to infer authentication from a separate configuration flag.
- The outcome distinguishes `AUTHENTICATED`, `UNAUTHENTICATED`, and `NOT_PRESENT` at the authoritative verification boundary.
- Receipt mappings are immutable views, preventing accidental post-verification mutation through the returned object.
- The adapter preserves the verifier method, receipt version, and non-secret key ID in its detail field.
- The existing `verified_lookup` method remains as a backward-compatible receipt-only wrapper.

## Limitations

- HMAC does not prevent deletion or rollback to an older valid database image.
- Key rotation and multi-key verification are not implemented by this adapter.
- The report engine does not receive key material and cannot independently
  repeat the HMAC calculation.
- A successful receipt authentication is not an approval-policy decision.

## Verification ledger

- Adapter: `src/imia/approval_receipt_assurance.py`
- Guard capability property: `src/imia/durable_approval_guard.py`
- UARE integration: `src/imia/universal_assurance_report.py`
- Tests: `tests/test_approval_receipt_assurance.py`
- Local execution: NOT PERFORMED.
- Exact-head CI and independent reproduction: pending.

 
## Provenance hardening

The report engine accepts an `ApprovalReceiptVerification` as adapter-verified only when it carries the adapter module's private in-process provenance marker. This prevents ordinary callers from constructing a plain dataclass with `status="AUTHENTICATED"` and having it silently treated as a verified result. The marker is an API-integrity safeguard, **not** a security boundary against hostile Python code in the same process; callers must still protect process integrity and the host HMAC key. A caller-supplied status string remains explicitly an assertion, not verification.


The regression suite includes a forged-result case to ensure a caller-created `AUTHENTICATED` dataclass cannot be mistaken for verifier output by the report API.
