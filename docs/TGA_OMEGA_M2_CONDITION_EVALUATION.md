# TGA-Ω M2.4 — Evidence-bound precondition and postcondition assessment

## Purpose

M2.4 evaluates declared transformation-plan conditions against explicit
evidence envelopes. It is a read-only assessment layer: it does not execute
plans, authorize actions, independently authenticate evidence, or reconcile
research-gap closure.

## Interface

`src/imia/tga_condition_evaluator.py` provides:

- `create_condition_evidence(...)`: creates a deterministic evidence envelope
  bound to a plan, condition, phase, source/target state digest, external
  artifact digest, evaluation-context digest, and named method/version.
- `evaluate_plan_conditions(plan, evidence_records)`: validates the plan and
  each matching evidence envelope, then reports condition-level and
  phase-level assessments.

A PRECONDITION record must observe the plan's exact source-state digest.
A POSTCONDITION record must observe the exact declared target-state digest.
Evidence bound to another plan, source, or state is STALE. Malformed envelopes
or digest mismatches are INVALID. Both supporting and contradicting records
are retained and produce CONFLICTED rather than being averaged or discarded.

## Assessment vocabulary

| Status | Meaning |
|---|---|
| `SUPPORTED` | One or more internally consistent evidence declarations support the condition |
| `CONTRADICTED` | Evidence declarations contradict the condition |
| `CONFLICTED` | Supporting and contradicting declarations coexist |
| `NOT_ASSESSED` | No matching evidence was supplied |
| `STALE` | Evidence is bound to a different plan or state |
| `INVALID` | Evidence envelope, schema, or digest is malformed or inconsistent |

Phase summaries use `ALL_SUPPORTED`, `CONTRADICTED`, `CONFLICTED`,
`STALE`, `INVALID`, `INCOMPLETE`, and `NOT_ASSESSED`. No missing evidence
is converted to PASS, false, or zero.

## Trust and authority boundaries

A matching SHA-256 digest establishes payload consistency, not who created
the evidence, whether the external artifact is authentic, or whether the
observation is true. The evaluator therefore always reports:

- `evidence_authenticity: UNVERIFIED`
- `evidence_truth: UNVERIFIED`
- `independent_verification: NOT_PERFORMED`
- `execution: NOT_AUTHORIZED`
- `authorization: NOT_REQUESTED`
- `gap_closure: NOT_AUTHORIZED`

The evidence-construction helper is a packaging utility, not an attestation
service. Independent artifact validation, producer authentication, reviewer
enrollment, and trust policy belong to later M2.7/M2.7.1 work. No plan object
or canonical catalog is mutated.

## Tests

`tests/test_tga_condition_evaluator.py` covers missing evidence, source and
target state binding, stale plan binding, digest tampering, contradictory and
conflicting evidence, unknown conditions, malformed plans, and authority
boundaries.

Run:

```bash
python -m pytest tests/test_tga_condition_evaluator.py tests/test_tga_transformation_plan.py tests/test_tga_dependency_graph.py -q
```

Hosted exact-head CI and independent review must be inspected before this
increment is accepted.
