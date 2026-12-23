# M73 — Persistent Campaign Execution Envelope

## Scope

M73 introduces a versioned, JSON-compatible execution envelope and an append-only,
hash-chained JSONL ledger. It records successful, failed, and timed-out executions;
input and output digests; source commit and implementation identifiers; environment
and parameter metadata; claim/evidence references; and explicit replay classification.

## Assurance boundary

SHA-256 detects accidental or deliberate content changes when the expected digest is
retained. It does not authenticate the author, source, environment, measurement, or
scientific claim. A replay classification is metadata, not proof of independence.
Same-runtime replay must never be described as independent reproduction.

## API

- `create_execution_envelope(...)`: validates and creates an execution record.
- `verify_execution_envelope(record)`: checks record shape and input/output digests.
- `append_execution(path, record)`: appends a record to a hash-chained ledger.
- `verify_ledger(path)`: checks chain integrity, sequence, unique run IDs, and records.

## Failure semantics

Failed and timed-out executions remain first-class records and require an error object.
They do not receive an output digest. Existing ledger corruption blocks further appends.

## Deferred integration

This milestone adds the persistent record primitive. Wiring the existing six-campaign
runner to emit these records, generating campaign dossiers/PDFs, and independent
execution across distinct environments remain subsequent acceptance criteria.
