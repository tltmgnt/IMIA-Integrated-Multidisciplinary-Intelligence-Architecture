# Millennium Workspace ↔ Proof Registry Integration

## Purpose

This integration binds researcher-authored workspace obligations to IMIA's
existing proof registry. It reuses the theorem traceability and prerequisite
audit components rather than creating a parallel claim-governance system.

## Register workspace obligations

```python
from imia.millennium_workspace import (
    new_workspace, register_obligation_claims, save_workspace,
)
from imia.proof_registry import ProofRegistry

workspace = new_workspace("p-vs-np")
registry, mapping = register_obligation_claims(workspace, ProofRegistry())
workspace["proof_registry"] = registry.to_dict()
save_workspace(workspace, "research/millennium/p-vs-np.json")
```

Each obligation receives a stable claim ID:

`millennium:<problem-id>:<obligation-id>`

Claims are created in `PROPOSED` state. Existing matching claims are retained;
if a generated ID already exists with a different statement, registration fails
rather than silently merging two mathematical statements.

## Formal-check synchronization

Use the existing `register_formal_check` API in
`imia.formal_verification` to add a Lean check to the proof registry, then
call `synchronize_formal_checks(workspace, registry)`. This copies check
references and outcomes to matching obligations. It does not change obligation
status, problem claim state, or proof-registry claim state.

## Prerequisite audit

`audit_workspace_obligation(...)` delegates to
`audit_theorem_prerequisites`. Researchers/reviewers supply the required
assumption and prerequisite-claim IDs. The audit checks registration, active
assumption state, dependency edges, prerequisite claim state, cycles, passed
formal check, and approved theorem-to-claim traceability.

The audit is non-mutating. A clear audit means only that the supplied registry
satisfies the declared structural checks. It does not establish that the
researcher supplied all mathematically necessary premises or that the encoded
theorem proves the intended Millennium statement.

## Safety boundaries

- No claim promotion occurs during registration, synchronization, or audit.
- Exact statement matching is a screening condition, not semantic equivalence.
- A successful Lean check applies only to the encoded artifact and its declared
  axioms, imports, toolchain, and dependencies.
- An obligation marked `DISCHARGED_PROPOSED` remains a researcher proposal.
- The workspace's `solution_claim` remains false; the orchestrator cannot
  certify a Millennium solution.
