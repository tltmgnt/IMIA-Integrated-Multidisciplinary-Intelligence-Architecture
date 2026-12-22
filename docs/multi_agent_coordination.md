# Cross-Agent Mathematical Research Coordination

## Purpose

Milestone 168 coordinates registered mathematical research tasks across
specialized agent roles. It provides explicit assignment, dependency, evidence
reporting, statement/source binding, and conflict reconciliation.

## Agent roles

RESEARCH, MATHEMATICAL_REASONING, PROOF_DECOMPOSITION,
COMPUTATIONAL_EXPERIMENT, COUNTEREXAMPLE_RED_TEAM,
LEAN_FORMALIZATION, and INDEPENDENT_VERIFICATION.

Agents must declare a required role and capability match before assignment.
The registry records organization as supplied metadata; it does not authenticate
the agent, person, or organization.

## Coordination workflow

1. Register agents and their declared capabilities.
2. Register candidate-specific tasks against exact statement and source digests.
3. Declare task dependencies and assign compatible agents.
4. Record agent reports with outcome, evidence digest, polarity, and exact bindings.
5. Assess dependency readiness, stale bindings, and cross-agent conflicts.
6. Produce a deterministic, integrity-validated coordination report.

Contradictory supporting and contradicting reports block task advancement and
require review. Reports remain preserved rather than being overwritten.

## Limitations

This is a coordination and record-reconciliation layer, not an autonomous
multi-agent runtime. It does not launch agents, authenticate identities,
inspect referenced evidence, execute Lean, or determine mathematical truth.
Agent outcomes and evidence digests are caller-supplied. Dependency completion
means a recorded workflow outcome, not a verified theorem result.

Reports preserve `proof_validity=NOT_VERIFIED`,
`theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.
