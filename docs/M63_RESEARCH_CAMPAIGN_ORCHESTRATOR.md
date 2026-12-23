# M63 — Autonomous Research Campaign Orchestrator Ω

## Purpose

M63 turns structured findings from prior reproduction, adversarial-validation,
and generalization work into a prioritized follow-up campaign. It separates
planning from execution and requires an explicitly injected runner for execution.

## Workflow

1. Accept structured findings with source milestone, category, description,
   and provenance identifiers.
2. Filter by the caller's allowed categories and prioritize known failure classes.
3. Create bounded tasks with explicit objectives and evidence requirements.
4. Execute at most the configured task and execution-unit budgets.
5. Persist inputs, task definitions, outputs, exceptions, and campaign status.

## Example

```python
from m63_research_campaign_orchestrator import (
    Finding, CampaignPolicy, ResearchCampaignOrchestrator,
)

engine = ResearchCampaignOrchestrator("campaigns.sqlite")
findings = [
    Finding("failure-1", "M62", "generalization_failure",
            "Prediction error exceeds tolerance in domain B", ("prov-17",)),
]
plan = engine.plan("cycle-001", findings)
# Planning only: no task execution occurs.
result = engine.run(
    "cycle-001", findings,
    runner=my_explicit_task_runner,
    policy=CampaignPolicy(max_tasks=5, max_execution_units=3),
)
```

## Governance and assurance

- Planning is deterministic for identical ordered inputs and policy.
- Execution requires caller-provided runner code; no generated code is evaluated.
- Task count and execution units are bounded by policy.
- Runner exceptions and non-JSON outputs are recorded as failures.
- Required evidence includes objective, criteria, inputs, method versions,
  raw outputs, negative results, environment, and provenance.
- No claim lifecycle state is promoted or altered.
- A completed task is not a validated result, independent reproduction, or proof.

## Limitations

The orchestrator does not authenticate finding sources, runner identity,
independence, data quality, or the scientific adequacy of an experiment.
The runner is not sandboxed. SQLite is an evidence log, not tamper-proof storage.
A production deployment would need authenticated identities, isolated execution,
resource metering, external artifact storage, and independent review.

## Validation

Regression tests cover prioritization, budget enforcement, planning-only mode,
exception capture, stop-on-error, invalid inputs, persistence, and output
serialization. Test and CI execution must be independently confirmed.
