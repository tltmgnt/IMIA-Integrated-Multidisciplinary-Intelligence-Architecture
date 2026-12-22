# IMIA Milestone 18 — Evidence-Weighted Hypothesis Updating & Temporal Revalidation Ω

## Purpose

Aggregate explicitly registered evidence for a claim/hypothesis pair, make
weighting assumptions visible, preserve assessment history, and create
versioned temporal revalidation events when the evidence is absent, stale,
contradictory, or unresolved.

## Evidence model

Each immutable evidence record declares:
- evidence, claim, and hypothesis identifiers;
- outcome: SUPPORTS, CONTRADICTS, INCONCLUSIVE, STALE, or MISSING;
- quality and independence metadata in [0, 1];
- source reference and SHA-256 source digest;
- timestamp and optional finite-JSON metadata.

The declared effective weight is:

`w_i = quality_i × independence_i`

The directional balance is:

`support_weight / (support_weight + contradiction_weight)`

This is a descriptive bookkeeping statistic, not a probability, calibrated
confidence, or scientific truth score. Inconclusive, stale, and missing
evidence are reported separately and do not silently count as support.

## Assessment states

- `NO_EVIDENCE`
- `REVALIDATION_REQUIRED_STALE_OR_MISSING_EVIDENCE`
- `SUPPORT_WEIGHT_PREDOMINANT`
- `CONTRADICTION_WEIGHT_PREDOMINANT`
- `INSUFFICIENT_DIRECTIONAL_EVIDENCE`
- `MIXED_OR_UNRESOLVED_EVIDENCE`

Thresholds are caller-declared policy parameters. The default support and
contradiction thresholds are 0.7 and 0.3. They do not determine scientific
validity or authorize claim acceptance.

## Temporal revalidation workflow

`assess(...)` creates an immutable assessment and, when warranted, a
`imia.temporal-revalidation-event/1.0` event. The event binds claim and
hypothesis identifiers, optional temporal node ID, assessment ID, evidence
IDs, and evidence digest. It requests review/reassessment and explicitly
forbids automatic invalidation.

`submit_revalidation(event, authorized_submitter)` delegates submission to
an explicitly supplied governance adapter. The adapter must return an
`ACCEPTED` response with the same event ID and a non-empty receipt. This
module does not directly modify TemporalRegistry or fabricate authorization.

## Audit and limitations

Evidence, assessments, and submission receipts are append-only at the SQL
row level. Assessment history is hash-chained and can be checked with
`verify_assessment_ledger()`. The local database is tamper-evident, not
tamper-proof against privileged administrators or full database replacement.

Evidence quality and independence are declared metadata; distinct evidence
IDs do not prove independent sources. Source digests bind supplied evidence
references to a declared digest but do not authenticate the source. An
accepted revalidation event means the adapter acknowledged submission, not
that the claim was approved, rejected, or scientifically validated.

## Tests

Eight focused tests are provided:

```bash
pytest -q tests/test_hypothesis_evidence.py
```
