# IMIA TGA–TECT-X Proof Reassessment

## Purpose

This milestone connects the proof dependency registry to structural Topological
Gap Analysis (TGA) and a governed TECT-X claim-review queue. A changed
prerequisite can trigger downstream claim reassessment while preserving the
original registry and unrelated claims.

## Execution path

1. Validate the proof registry and all dependency endpoints.
2. Identify direct and indirect dependents of the changed artifact.
3. Reopen downstream claims previously marked SUPPORTED or REPRODUCED.
4. Preserve their evidence references and provenance.
5. Optionally compare observed and target scientific-system topology.
6. Emit a TECT-X review queue requiring human review.
7. Keep automatic claim promotion disabled.

## TGA integration

When both an observed and target ScientificSystem are supplied, IMIA calls
the existing topology comparison engine and returns missing/unexpected nodes
and edges. If neither is supplied, the workflow still computes dependency
impact and claim reopening. Supplying only one system is rejected.

TGA output is a structural comparison. A missing edge or node is not itself
proof that a mathematical statement is false.

## TECT-X transition gate

The transition helper supports the registry's claim states. Transitions to
SUPPORTED or REPRODUCED require:
- at least one evidence ID;
- a named reviewer;
- a verification-record ID; and
- a non-empty rationale.

These fields establish an auditable governance record. They do not establish
that the underlying mathematics is correct. Formal proof checking and expert
review remain separate acceptance requirements.

## API example

```python
from imia.proof_registry import Claim, Dependency, ProofRegistry
from imia.research_governance import reassess_dependency_change

registry = ProofRegistry(
    claims=[
        Claim("lemma-1", "Prerequisite lemma", "SUPPORTED", ("evidence-1",)),
        Claim("theorem-1", "Dependent theorem", "REPRODUCED", ("evidence-2",)),
    ],
    dependencies=[Dependency("lemma-1", "theorem-1")],
)

report = reassess_dependency_change(registry, "lemma-1")
assert report["tect_x"]["automatic_promotion"] is False
```

## Acceptance tests

Tests cover dependency propagation, deterministic review queues, TGA missing
structure, paired input validation, invalid-registry rejection, TECT-X gate
requirements, provenance capture, and preservation of unrelated claims.

## Limitations

The implementation does not infer semantic dependencies, assess evidence
quality, execute Lean proofs, or establish a Millennium Prize result. Human
review is required before governed claim-state decisions.
