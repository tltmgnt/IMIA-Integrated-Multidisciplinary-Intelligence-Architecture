# Milestone 172 — Autonomous Research Execution and Feedback Integration

## Purpose

Connect campaign-scoped research tasks to dependency-aware dispatch planning
and exact-binding result reconciliation. This milestone adds an execution
control plane, not an autonomous agent runtime.

## Lifecycle

1. Register tasks with campaign, problem, candidate, statement ID/version/digest,
   source digest, input-manifest digest, required role/capability, and dependencies.
2. Register agents with declared roles and capabilities.
3. Validate that every dependency exists, is acyclic, and belongs to the same
   problem and exact statement/source binding.
4. Call `plan_dispatch` to produce deterministic dispatch envelopes for
   dependency-ready tasks. The lexicographically first eligible agent is
   selected for reproducible scheduling.
5. An external executor may run the task and return a result. Call
   `record_result` to verify agent, task, statement, source, and input-manifest
   bindings before recording the report.
6. Call `assess_execution` to separate completed records, review-needed
   outcomes, contradictions, failures, inconclusive outcomes, and blocked work.

## Feedback semantics

- `COMPLETED` records a completed task report and may satisfy downstream
  dependency scheduling. It is not mathematical acceptance.
- `SUPPORTS` and `CONTRADICTS` enter `NEEDS_REVIEW`; neither automatically
  satisfies dependencies. Contradictions are surfaced as explicit feedback.
- `INCONCLUSIVE` and `FAILED` remain distinct terminal task outcomes.
- A missing eligible agent or unresolved prerequisite blocks dispatch.
- A stale or mismatched statement/source/input digest rejects the result.
- Re-running the planner does not duplicate dispatch for already dispatched
  or terminal tasks; blocked tasks can be reconsidered after prerequisites or
  agent availability change.

## Example

```python
from imia.autonomous_research_execution import (
    create_execution_registry, register_task, register_agent, plan_dispatch,
)

registry = create_execution_registry("rh-campaign-run")
registry = register_task(
    registry, task_id="derive-bound", campaign_id="rh-campaign",
    problem_id="riemann-hypothesis", candidate_id="candidate-1",
    statement_id="RH-v1", statement_version=1,
    statement_sha256="a" * 64, source_sha256="b" * 64,
    required_role="RESEARCH", required_capability="analytic-reasoning",
    description="Analyze a scoped analytic-number-theory subproblem",
    input_manifest_sha256="c" * 64,
)
registry = register_agent(registry, agent_id="research-agent-1",
    role="RESEARCH", capabilities=("analytic-reasoning",))
registry, dispatch_envelopes = plan_dispatch(registry)
# Dispatch envelopes are prepared for an external executor; no agent is launched.
```

## Validation and trust boundaries

The synthetic test suite covers deterministic registration, duplicate and
unknown tasks, cross-problem dependency rejection, no-agent blocking,
deterministic agent selection, envelope integrity, agent/result binding,
stale statement rejection, dependency unlock after completion, contradiction
feedback, and proof-state invariants.

This module does not launch an agent, call a model, execute code or experiments,
run Lean, inspect result artifacts, authenticate agent identity, verify evidence
digest provenance, or establish mathematical truth. Agent identities and
capabilities are declared inputs. A `COMPLETED` task is an execution report,
not a completed proof obligation.

Every assessment preserves:

- `proof_validity = NOT_VERIFIED`
- `theorem_resolution = NOT_ASSESSED`
- `claim_state_mutated = false`

A production runtime still needs authenticated agent identities, isolated
execution, resource/time limits, artifact capture, reproducible environment
attestation, independent review, and operational monitoring.
