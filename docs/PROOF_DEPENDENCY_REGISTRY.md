# IMIA Proof Dependency Registry

The proof registry makes theorem claims and assumptions explicit, records directed
prerequisite relationships, and computes deterministic downstream impact.

## Model

- **Claim**: a mathematical statement with a governed claim state, evidence IDs,
  and provenance references.
- **Assumption**: an explicit premise with an independently tracked lifecycle.
- **Dependency**: a directed edge from prerequisite to dependent artifact.

The registry validates unique artifact IDs, known endpoints, status vocabularies,
and duplicate edges. Cycles are permitted in the stored graph but traversal is
cycle-safe; a cycle should be reviewed as a possible modeling issue.

## Change-impact behavior

When a prerequisite changes, IMIA can:
1. identify direct dependents;
2. traverse all indirect dependents in deterministic breadth-first order;
3. report supported/reproduced claims that should be reopened;
4. produce a new registry in which only those downstream claims move to
   `UNDER_REVIEW`.

The report operation is read-only. The invalidation operation returns a new
registry and preserves unrelated claims, assumptions, evidence references,
and provenance.

## Example

```python
from imia.proof_registry import Assumption, Claim, Dependency, ProofRegistry

registry = ProofRegistry(
    claims=[
        Claim("lemma-1", "A prerequisite lemma", "SUPPORTED"),
        Claim("theorem-1", "A dependent theorem", "REPRODUCED"),
    ],
    assumptions=[Assumption("A-1", "A stated hypothesis")],
    dependencies=[
        Dependency("A-1", "lemma-1"),
        Dependency("lemma-1", "theorem-1"),
    ],
)

assert registry.validate() == []
impact = registry.invalidation_report("A-1")
revised = registry.invalidate_downstream("A-1")
```

## Governance boundary

A registry status is workflow metadata, not a mathematical truth oracle.
`SUPPORTED` and `REPRODUCED` must be backed by evidence and review records.
Reopening a claim does not prove it false; it marks the claim as requiring
reassessment after a dependency changes. No registry operation certifies a
Millennium Prize solution.
