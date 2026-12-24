# BURA-Ω Runtime Integration

## Purpose

`imia.bura_runtime.BURAResearchRuntime` connects the BURA foundation/frontier
contracts to IMIA's existing `OpenEndedResearchOrchestrator`. It does not create
a parallel policy engine.

## One finite cycle

1. Validate the BURA plan and assess the proposed frontier.
2. Select only affordable items within BURA's per-cycle task limit.
3. Reserve the selected frontier items' estimated costs, then create a cycle-local
   orchestrator using the existing injected adapters and policy with the remaining
   execution budget and question limit clamped to BURA's limits. The combined
   frontier reservation plus execution budget cannot exceed the BURA cycle budget.
4. Run the existing policy-governed research lifecycle.
5. Retain the orchestrator's actual output, audit status, failures, blocked stages
   and remaining queue.
6. Mark processed frontier items INCONCLUSIVE pending independent review.
7. Convert adapter-returned follow-up questions into new PROPOSED frontier items,
   retaining parent lineage and a declared estimated cost.
8. Return the updated plan for a later finite cycle.

## Safety and epistemic boundaries

- Missing adapters remain unavailable; no synthetic output is substituted.
- Existing open-research policy still controls resource ceilings and operational
  approval requirements.
- A returned follow-up is a research candidate, not a discovery or accepted claim.
- A processed question is marked INCONCLUSIVE, not validated.
- No knowledge promotion is performed.
- The runtime does not enforce wall-clock, CPU, memory, network or sandbox limits;
  those belong to the execution host.
- The injected orchestrator's event audit is reported, but hash chaining does not
  authenticate the event producer or establish truth.

## API sketch

~~~python
runtime = BURAResearchRuntime(plan, orchestrator)
result = runtime.run_cycle("cycle-001")
next_plan = runtime.plan
~~~

Each call executes at most one finite cycle. Repeated calls can continue while new
frontier candidates exist and while the caller's external scheduler permits.
