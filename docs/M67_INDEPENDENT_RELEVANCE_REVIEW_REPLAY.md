# M67 — Independent Relevance-Review Replay

## Objective

M66 records human judgments about whether registry evidence is pertinent to a
proposed correspondence. M67 adds a replay contract that binds a separately
declared execution to the exact M66 mapping, evidence snapshot, and normalized
review-set digest.

## Replay contract

The reproduction record includes:
- mapping ID and digest;
- evidence snapshot digest;
- original and replayed review-set digests;
- replay output digest;
- reproduction ID, operator, implementation, environment, timestamp;
- method and method-difference descriptions;
- an explicit execution-attestation value.

The operator must differ from every reviewer represented in the M66 result.
All digest bindings must match exactly. A mismatch or incomplete M66 assessment
fails closed.

## Result semantics

A matching replay is labeled `REPRODUCED_REVIEW_RECORD`. This means only that
the declared replay record matches the normalized M66 review records. The
validator cannot observe execution, authenticate identities, inspect an
independent implementation, or prove environmental separation.
The output always keeps `independent_execution_verified=false`.

## Assurance boundary

Replaying a reviewer judgment is not reproducing the underlying scientific
experiment or validating the truth of the judgment. Even a matching replay
does not establish evidence sufficiency, logical entailment, cross-domain
equivalence, or a theorem. Human and independent technical review remain
necessary.

## Acceptance criteria

1. Replay is permitted only for complete M66 `UNDER_REVIEW` assessments.
2. Mapping and evidence snapshot bindings must match exactly.
3. Original and replayed review-set digests must equal the computed M66 digest.
4. The replay operator must differ from every listed reviewer.
5. Missing or invalid execution metadata fails closed.
6. Successful replay remains a review-record result, not scientific support or proof.

## Files

- `src/imia/cross_domain_evidence_reproduction.py`
- `tests/test_cross_domain_evidence_reproduction.py`
