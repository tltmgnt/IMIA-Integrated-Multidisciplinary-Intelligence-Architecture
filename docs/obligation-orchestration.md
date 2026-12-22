# Obligation evidence orchestration

The orchestrator validates the obligation registry and executes explicitly
assigned versioned checks through the unified evidence registry. Assignments
map obligation IDs to (candidate ID, manifest) pairs. It reports evidence,
replay results, source digests, dependency blockers and unassigned obligations.
Inputs are caller supplied. Candidate-to-obligation semantic correspondence
and source authenticity require independent review. Checks are not inferred
from natural-language statements. No state is promoted, and all dependencies
remain unresolved in this workflow. Output order is deterministic by ID.

This is a bounded orchestration component, not autonomous theorem proving.
A successful replay is not proof of an obligation or the Riemann Hypothesis.
The caller must supply valid manifests and candidate reviews. Errors abort
the run rather than silently marking obligations complete.
