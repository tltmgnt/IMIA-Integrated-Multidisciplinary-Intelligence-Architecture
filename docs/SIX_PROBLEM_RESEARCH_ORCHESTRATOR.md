# Six-Problem Research Orchestrator

## Purpose

The orchestrator turns the six-track Millennium registry into persistent,
independent research workspaces. Each workspace stores a problem-specific
starter obligation scaffold, researcher updates, evidence references, and
formal-check references. It produces a dashboard without certifying a theorem.

## Quick start

From the repository root after `pip install -e .`:

```bash
python -m imia.millennium_workspace list
python -m imia.millennium_workspace init riemann-hypothesis
python -m imia.millennium_workspace dashboard riemann-hypothesis
python -m imia.millennium_workspace dashboard
```

Initialize each track separately:

```bash
for problem in riemann-hypothesis navier-stokes yang-mills-mass-gap hodge-conjecture birch-swinnerton-dyer p-vs-np; do
  python -m imia.millennium_workspace init "$problem"
done
```

Workspaces are JSON files under `research/millennium/` by default. Use
`--directory PATH` to select another directory. Initialization refuses to
overwrite an existing workspace.

## Python API

```python
from imia.millennium_workspace import (
    add_obligation, attach_evidence, attach_formal_check, dashboard,
    load_workspace, save_workspace, update_obligation,
)

workspace = load_workspace("research/millennium/p-vs-np.json")
obligation_id = add_obligation(
    workspace, "Prove the required lower bound in the stated model"
)
attach_evidence(workspace, obligation_id, "evidence:source-001")
attach_formal_check(workspace, obligation_id, "lean-run-001", "PASSED")
update_obligation(workspace, obligation_id, "IN_PROGRESS")
print(dashboard(workspace))
save_workspace(workspace, "research/millennium/p-vs-np.json")
```

Obligation states are `OPEN`, `IN_PROGRESS`, `BLOCKED`,
`DISCHARGED_PROPOSED`, and `REJECTED`. The word "proposed" is deliberate:
a researcher marking an obligation discharged does not cause a theorem or
problem-level claim to be accepted. Formal-check states are `NOT_RUN`,
`PASSED`, `FAILED`, and `INCONCLUSIVE`; they are evidence references, not
automatic proof certification.

## Dashboard interpretation

The dashboard reports total obligations, counts by state, required active
obligations, evidence links, and formal-check links by result. It reports
problem-level claim state separately and always sets `solution_claim` to false.
A 100% count of researcher-entered obligations is not proof completeness:
the obligation decomposition may omit essential mathematics, encode a wrong
statement, or rely on false assumptions.

## Current limits

- Starter obligations are scaffolds, not exhaustive formal decompositions.
- Evidence and formal-check IDs are references; the orchestrator does not fetch
  or authenticate external evidence.
- It does not run Lean, infer mathematical dependencies, generate a proof, or
  promote TECT-X claim state.
- Human mathematical review, statement fidelity, axiom/dependency review,
  independent reproduction, and Clay's prize rules remain necessary.
- Re-check the official Clay problem pages before each campaign:
  https://www.claymath.org/millennium-problems/
