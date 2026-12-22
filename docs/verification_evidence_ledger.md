# Durable Verification Evidence Ledger

## Purpose

Milestone 190 adds a portable, append-only ledger for evidence used by IMIA's
mathematical research and proof-assurance workflow. Every record binds an
evidence item to a problem, exact statement version and digest, candidate,
source digest, artifact digest, method, verifier declaration, and provenance
reference. Optional fields bind a TGA gap/obligation, verifier report, runtime
environment, and policy.

## Integrity model

- Records are immutable dataclasses with monotonically increasing sequence numbers.
- Each record hashes its canonical JSON payload and the prior record hash.
- Duplicate evidence identifiers, replay, sequence discontinuity, altered
  payloads, and broken chain links are rejected.
- Supersession is explicit, theorem-scoped, backward-only, and single-successor.
  The prior record remains in the ledger and is labeled SUPERSEDED in exports.
- JSON snapshots round-trip through schema validation. Audit exports include a
  deterministic export digest, chain tip, stale-binding indicators, and lifecycle
  labels. `verify_audit_export` independently recomputes record and chain hashes.
- Current bindings can mark records stale when theorem version/digest, source,
  environment, or policy identity changes.

## Outcome semantics

Outcomes are evidence classifications, not theorem states:
OBSERVED, SUPPORTED, CONTRADICTED, INCONCLUSIVE, VERIFIED, and REJECTED.
A VERIFIED record requires a verifier-report digest and provenance reference.
Those references are still declarations supplied to the ledger; this module
does not authenticate the verifier, fetch or inspect the report, execute Lean,
or prove that the report corresponds to a genuine kernel run.

## Persistence and security boundaries

The JSON snapshot is portable serialization, not a transactional database.
Durable storage, atomic writes, concurrent-writer locking, access control,
trusted timestamps, key management, and digital signatures must be supplied
by a deployment layer. SHA-256 hash chaining detects modification relative to
a trusted ledger tip; an attacker able to rewrite the entire ledger can
recompute an unsigned chain. HMAC/signatures and external anchoring are separate
trust controls and are not claimed here.

The ledger does not prove theorem truth, validate mathematical semantics,
infer completeness of evidence, or mutate claim status. It preserves
`proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and
`claim_state_mutated=false`.

## API

- `VerificationEvidenceLedger.append(...)` returns a new ledger and record.
- `to_json()` and `from_json(...)` serialize/validate a complete snapshot.
- `export_audit(current_bindings=...)` emits a canonical audit payload.
- `verify_audit_export(...)` recomputes its digest and verifies the full chain.

## Validation

The accompanying tests are synthetic unit tests. Their inclusion does not
mean the test suite or CI has executed; execution status must be read from the
repository's workflow results.
