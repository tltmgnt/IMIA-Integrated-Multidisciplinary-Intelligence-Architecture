# UEM-Ω Event Intake v1

## Purpose

The event intake module converts one untrusted observation into a typed,
noncanonical candidate record. It is an intake boundary, not a detector, event
resolver, semantic mapper, evidence verifier, recovery engine, or TECT-X
authority.

## Input contract

A JSON object supplies:

- `source_id`: non-empty source identifier.
- `observed_at`: ISO-8601 timestamp with an explicit timezone.
- `source_trust`: `TRUSTED`, `UNKNOWN`, or `UNTRUSTED`.
- `severity`: `S0` through `S4`.
- `description`: non-empty observation description.
- `candidate_class`: optional discovery class; defaults to `UNKNOWN`.
- `evidence_refs`: optional list of unique, non-empty evidence references.

Malformed inputs raise `EventIntakeError`; they are not silently coerced.

## Disposition

- `QUARANTINE`: source trust is unresolved/untrusted, evidence references are
  absent, semantics are unresolved (UNKNOWN, EMERGENT, or ADVERSARIAL), or
  severity is S4.
- `REVIEW_REQUIRED`: the minimum intake conditions are present, but a human
  semantic and governance review is still required.

No intake disposition means ACCEPT. Every record keeps
`semantic_review_status=NOT_REVIEWED`, `coverage_status=NOT_ASSESSED`, and
`tect_x_decision=NOT_EVALUATED`.

## Identity and integrity

Each observation receives a UUID-based `candidate:` identifier outside the
canonical `E###` namespace. Canonical event and operational scenario IDs are
never allocated by this module. A SHA-256 digest detects accidental or
subsequent record changes; it is not a digital signature, source
authentication, or trusted timestamp.

## Explicit non-goals

This increment does not claim complete event discovery, approved taxonomy
mappings, evidence authenticity, lifecycle coverage, automatic recovery,
independent reproduction, or theorem verification. Those require separate
implementations and evidence gates.
