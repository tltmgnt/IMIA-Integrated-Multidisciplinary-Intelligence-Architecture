# M35 — Six-Campaign Execution & Proof Assurance

## Objective

Add a machine-checkable contract for moving a Millennium research workspace from
a planned campaign to an executed, independently reproduced, human-reviewed
research record. This is an assurance-record validator, not an autonomous theorem
solver or mathematical truth oracle.

## Campaign coverage

The validator accepts only the six registered non-Poincaré tracks:
Riemann Hypothesis, Navier–Stokes, Yang–Mills mass gap, Hodge Conjecture,
Birch–Swinnerton-Dyer, and P versus NP.

## Required lifecycle evidence

1. **Preregistration:** frozen target statement, HTTPS source, source-check date,
   assumptions, hypotheses, methods, search bounds, falsification tests, and
   known limitations.
2. **Execution:** run identifier, timestamps, method, configuration, retained
   JSON-compatible output, and canonical output digest.
3. **Independent reproduction:** distinct implementation and operator identifiers,
   execution timestamp, method-difference description, and matching output digest.
4. **Target-fidelity assessment:** explicit target-object mapping, assumption
   alignment, invariant-preservation argument, and error/convergence argument.
5. **Human review:** named reviewer and explicit accept/reject/revise decision.
6. **Formal proof (optional):** compiler result, artifact digest, and statement
   fidelity review. A successful compiler result is still not theorem acceptance.

## API

```python
from imia.campaign_assurance import evaluate_campaign

assessment = evaluate_campaign(campaign_bundle)
if assessment["errors"]:
    print("BLOCKED", assessment["errors"])
```

The result includes a deterministic record digest, assurance state, validation
errors, proof-artifact disposition, and explicit non-promotion invariants.

## Fail-closed policy

- Missing preregistration fields block the campaign record.
- Output digest mismatch blocks acceptance.
- Reproduction must declare a different implementation and operator and reproduce
  the retained output digest.
- A surrogate requires a named human reviewer and remains labelled as surrogate
  evidence; it is never represented as target-level evidence.
- Human review is required for every complete record.
- A formal compile pass is recorded as compiled pending semantic review.
- `claim_state_changed` is always false, `solution_claim` is always false, and
  `theorem_resolution` remains `NOT_ASSESSED`.

## Tests

The test suite covers missing/unknown campaign registration, complete records,
digest tampering, same-implementation and same-operator reproduction attempts,
missing fidelity arguments, surrogate labelling, human-review requirements, and
the boundary between compilation and semantic theorem review.

Run:

```bash
pytest tests/test_campaign_assurance.py
ruff check src/imia/campaign_assurance.py tests/test_campaign_assurance.py
```

## Limitations and next integration

This milestone validates declared record structure and internal digest consistency.
It does not authenticate source URLs, independently execute arbitrary experiment
code, establish actual reviewer independence, inspect Lean proof semantics, or
verify that a surrogate faithfully represents a target. The next integration must
resolve evidence IDs against the evidence registry, persist campaign records,
connect upstream dependency invalidation, and exercise actual reproducible
experiments through registered adapters.
