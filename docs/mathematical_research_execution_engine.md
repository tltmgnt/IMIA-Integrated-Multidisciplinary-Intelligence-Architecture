# Milestone 155 — Mathematical Research Execution Engine

## Purpose

Orchestrate registered mathematical candidate executions in dependency order,
using the existing controlled prover-runner boundary and append-only execution
evidence registry.

## Workflow

1. Supply explicit candidate tasks; this milestone does not invent conjectures.
2. Bind each task to a registered problem statement ID and version.
3. Require exact statement text and source SHA-256 agreement.
4. Require the candidate claim to match the registered statement and problem provenance.
5. Topologically order tasks and reject unknown dependencies or cycles.
6. Dispatch only through the injected `ProofSearchRequest` runner interface.
7. Preserve execution attempts in `ExecutionEvidenceRegistry`.
8. Block downstream tasks unless every prerequisite has runner-reported `EXECUTED`.

## Status semantics

- `EXECUTED`: injected runner reported a zero exit code. This is not proof acceptance.
- `NOT_RUN`: no runner was supplied; the attempt record is preserved.
- `TIMED_OUT`: runner reported timeout.
- `FAILED`: runner failed, returned nonzero, or evidence append failed.
- `BLOCKED`: one or more prerequisite tasks did not complete with `EXECUTED`.

The execution engine does not mutate the proof registry. Every report retains
`proof_validity=NOT_VERIFIED` and `claim_state_mutated=false`.

## API

- `ResearchExecutionTask`
- `order_research_tasks`
- `execute_mathematical_research_plan`
- `validate_mathematical_research_execution_report`

## Trust and limitations

The runner is explicitly injected and remains a caller-trusted boundary. This
module does not launch processes, authenticate runner identity, inspect Lean
kernel logs, verify source authenticity, create proof terms, or establish
mathematical truth. A successful runner result is execution evidence only.
Kernel-verified proof acceptance and independent mathematical review remain
separate gates. Tests use synthetic statements and runner outputs only.
