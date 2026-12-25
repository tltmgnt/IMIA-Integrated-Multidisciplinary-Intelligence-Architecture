# W26.13 — Independent benchmark review and reproduction evidence

**Implementation:** Contract and regression-test foundation.  
**Validation:** Pending exact-head CI; no independent review or reproduction is claimed.

## Objective

Define a fail-closed record format for external review of a frozen W26.11 benchmark release and independent rerun of a W26.12 evaluation. Every attestation and reproduction receipt is bound to exact release and evaluation digests. Conflicts, failed review scopes, discrepancies and blocked reproductions remain explicit.

## Review attestation

`create_review_attestation(...)` requires a byte-valid W26.11 release, reviewer ID and affiliation, role, timezone-aware timestamp, conflict declaration, and results for six scopes: source/licensing; split/leakage; preregistration; candidate/baseline fairness; analysis plan; and artifact completeness.

`evaluate_review_set(...)` requires at least two attestations with distinct reviewer IDs and affiliations. Duplicate IDs/affiliations, unresolved conflicts, incomplete scope coverage, failed scopes, invalid digests and release mismatches prevent a complete declared review.

## Reproduction receipt

`create_reproduction_receipt(...)` binds the declared rerun to the W26.11 manifest digest, W26.12 evaluation digest, environment-lock artifact digest, reproducer identifier/affiliation, timestamp, command, outcome and reproduced output digest.

Outcomes are `exact_reproduction`, `discrepancy` or `blocked`. Exact reproduction requires a matching evaluation digest. Discrepancies require a description; blocked runs cannot claim an evaluation digest.

## Validation and interpretation boundary

Attestation hashes detect record changes after creation; they do not authenticate reviewer identity, institutional affiliation, independence, conflict declarations, review work, execution or environment provisioning. Distinct IDs and affiliations are declarations only. The contract does not inspect source licensing or dataset semantics. A matching output digest establishes byte-level equality of the reported digest, not that the computation actually ran or that the result is scientifically true.

The evaluator remains a fixed installed W26.8 engine; it does not execute arbitrary candidate code. Real acceptance requires independently sourced data, documented rights, preregistered split and analysis choices, reviewer records, retained environment and raw outputs, and a separately provisioned reproduction. Synthetic fixtures validate software contracts only.

## Acceptance gate

Do not mark W26.13 complete until a real release has independently reviewed provenance, licensing, split/leakage, preregistration, candidate/baseline fairness and analysis plan; at least two genuinely independent reviewers whose identities, affiliations and conflicts are verified outside this contract; and a separately provisioned reproduction with retained environment, commands, raw outputs and discrepancies.

No scientific-superiority or scientific-truth claim follows from this software contract or CI success.
