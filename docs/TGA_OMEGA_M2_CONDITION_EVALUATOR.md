# TGA-Ω M2.4 — Precondition and postcondition evidence evaluator

## Purpose

M2.4 evaluates evidence envelopes against the exact condition strings and
state/plan digests declared by a valid M2.2 transformation plan. It distinguishes
missing, malformed, stale/mismatched, unknown, and source-claimed outcomes.

## Evidence envelope

The versioned `imia.tga.condition-evidence.v1` envelope binds:
- the exact transformation-plan digest;
- phase (`PRECONDITION` or `POSTCONDITION`);
- exact declared condition string;
- source-state digest for preconditions or target-state digest for postconditions;
- an evidence reference;
- a declared outcome (`SATISFIED`, `NOT_SATISFIED`, or `UNKNOWN`);
- a canonical SHA-256 digest of the envelope payload.

The helper creates a self-consistent envelope only. It does not certify the
referenced evidence or its author.

## Evaluation semantics

- Missing evidence: `NOT_ASSESSED`.
- Invalid digest or binding: `NOT_ASSESSED`.
- Declared unknown: `UNKNOWN`.
- Declared negative: `CLAIMED_NOT_SATISFIED`.
- Declared positive: `CLAIMED_SATISFIED`.

A positive claim is not independently verified truth. The evaluator always
returns evidence authenticity `NOT_ASSESSED`, evidence truth
`NOT_ESTABLISHED`, independent verification `NOT_PERFORMED`, execution
`NOT_AUTHORIZED`, authorization `NOT_REQUESTED`, and gap closure
`NOT_AUTHORIZED`.

## Validation

Focused tests cover missing evidence, positive/negative/unknown claims,
plan/phase/condition/state mismatches, digest tampering, invalid plans, and
authority boundaries. Hosted exact-head CI and independent review remain
required before acceptance.
