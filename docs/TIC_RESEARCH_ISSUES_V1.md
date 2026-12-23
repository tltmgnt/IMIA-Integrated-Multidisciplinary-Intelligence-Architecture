# TIC research issue records v1

The `imia.tic-research-issues.v1` schema stores explicit contradictions, counterexamples, missing-evidence requests and uncertainty states.

## Record kinds

- `CONTRADICTION`: a finding is recorded as conflicting with a claim or another interpretation.
- `COUNTEREXAMPLE`: a finding is retained as a candidate counterexample; it is not automatically decisive.
- `MISSING_EVIDENCE`: identifies evidence still required to assess a claim or finding.
- `UNCERTAINTY`: records an explicit uncertainty classification.

Uncertainty classifications are `UNKNOWN`, `UNBOUNDED`, `BOUNDED`, `CALIBRATED` and `CONFLICTING`. These are labels, not probability guarantees.

## Lifecycle

Issues begin `OPEN` and may be `UNDER_REVIEW`, `RESOLVED`, `REJECTED` or `INCONCLUSIVE`. A resolved/rejected issue requires a review-record reference. The referenced review artifact is not authenticated by this schema.

The registry validates finding, claim and evidence references against caller-supplied identifier sets. Resolution plans expose missing-evidence requests and criteria without mutating claims or promoting findings.

## Limits

A counterexample record does not prove a claim false; the counterexample's assumptions, domain, measurement validity and reproducibility still require assessment. A contradiction record preserves competing interpretations rather than selecting a winner. An uncertainty label is not a calibrated statistical statement. Durable storage, access control and reviewer authentication are external responsibilities.
