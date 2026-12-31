# TGA-Ω∞ M2.2 — Digest-Bound Transformation Plan Contracts

**Status:** Implemented on feature branch; exact-head CI pending  
**Scope:** Versioned, digest-bound, non-executing transformation-plan proposal  
**Compatibility:** Additive. Existing TIC `build_gap_resolution_plan`, TGA recursion, GSI, TECT claim lifecycle, and execution-receipt ledger remain unchanged.

## Motivation

TIC already emits a useful non-executing resolution proposal, but its tasks do not have a typed plan identity bound to exact source/target states and a source-gap report. They also lack explicit preconditions, postconditions, dependencies, resource budgets, and risk classification.

M2.2 introduces a separate contract layer rather than replacing or silently changing the existing planner.

## Contract

`src/imia/tga_transformation_plan.py` provides:

- `create_transformation_plan(...)`: creates a versioned proposal bound to SHA-256 digests of the source state, target state, and source gap.
- `validate_transformation_plan(plan)`: reports schema, field, dependency, budget, risk, authorization-boundary, and digest errors.
- `verify_plan_integrity(plan)`: returns true only when the structural contract and canonical digest validate.

The contract requires:
- Unique non-empty preconditions and postconditions.
- Explicit dependency IDs, with no self-dependency.
- Positive integer time, operation, and memory budgets.
- One of LOW, MODERATE, HIGH, or CRITICAL risk levels.
- Exact source, target, and source-gap digests.
- Canonical JSON hashing with non-finite numbers rejected.

## Safety boundary

A valid digest establishes consistency of the supplied plan payload, not truth, provenance, approval, or safe execution.

Every generated plan explicitly records:
- `execution: NOT_AUTHORIZED`;
- authorization `NOT_REQUESTED` with no actor or approved digest;
- preconditions `NOT_ASSESSED`;
- postconditions `NOT_PERFORMED`;
- independent review `NOT_PERFORMED`.

The module contains no executor, no GitHub write action, no authorization verifier, and no gap-closure transition. A future authorization system must bind approval to the exact `plan_digest`, authenticate the approving principal, enforce expiry/revocation and scope, and separately verify preconditions before any execution capability is introduced.

## Tests

`tests/test_tga_transformation_plan.py` covers deterministic digests, tampering, malformed digests, empty/duplicate conditions, dependency errors, budget validation, risk classification, authorization promotion attempts, unknown fields, and schema mismatch.

Run:

```bash
python -m pytest tests/test_tga_transformation_plan.py tests/test_tga_decomposition.py tests/test_tic.py -q
```

**Acceptance status:** Source, tests, and documentation are committed to the feature branch. Focused tests, full-suite tests, hosted exact-head CI, and independent review remain pending until observed.
