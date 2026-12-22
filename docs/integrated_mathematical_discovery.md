# IMIA Milestone 174 — Integrated Mathematical Discovery Evaluation

## Objective

Provide a unified, read-only evaluation contract across six IMIA workstreams:
campaign orchestration, research execution, cross-problem evidence, research
reproducibility, external validation, and formal proof review.

## Exact binding

Every component snapshot is tied to the same problem, claim, candidate,
statement ID/version/digest, and source digest. Missing or stale component
records block readiness. Duplicate component records are rejected. Each
snapshot references a component-record digest and an evidence digest and has
its own canonical SHA-256 integrity digest.

## Evaluation outputs

- Component coverage: fraction of required components with a non-empty evidence
  digest.
- Workflow completion: fraction of required components marked COMPLETE.
- Missing, stale, incomplete, adverse, and explicitly blocked components.
- A deterministic evaluation digest.
- READY_FOR_FINAL_HUMAN_REVIEW only when all six exact-bound components are
  present, complete, and free of reported blockers or adverse outcomes.

The readiness label is an administrative handoff condition only. It is not
formal acceptance, proof verification, or a claim that the research result is
correct. In particular, a SUPPORTS review is not a theorem proof; CONTRADICTS,
DIVERGENT, REJECTED, FAILED, INCONCLUSIVE, BLOCKED, and NOT_REPRODUCED outcomes
remain adverse or unresolved.

## Trust boundaries

This milestone validates the structure and integrity of supplied snapshots. It
does not invoke upstream component validators automatically, inspect evidence
bytes, authenticate researchers/reviewers/runners, launch agents, rerun
experiments, execute Lean, or independently verify theorem statements.
Component-record and evidence digests are caller-supplied references. The
integration layer must be paired with authenticated upstream validation and
independent mathematical judgment before any acceptance decision.

All reports preserve proof_validity=NOT_VERIFIED,
theorem_resolution=NOT_ASSESSED, and claim_state_mutated=false.
