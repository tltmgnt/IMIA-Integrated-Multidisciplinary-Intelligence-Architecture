# Bounded-to-Unbounded Research Architecture (BURA-Ω)

Schema: `imia.bura-omega.v1`

## Definition

BURA-Ω separates two complementary research modes:

- **Bounded foundation:** a declared seed problem, domain, scope, assumptions, evidence references and validation state. This creates a stable, inspectable reference point.
- **Open-ended research frontier:** candidate questions may extend beyond, challenge, connect to or replace the initial scope. The frontier is allowed to evolve as results and contradictions arrive.

**Unbounded describes research scope, not computational resources.** Every execution cycle remains finite and governed by explicit limits on cost, task count, time/compute enforced by the execution host, and approval requirements for consequential actions. The BURA data contract explicitly records a finite per-cycle budget and cycle limit; it does not grant compute or execute tasks.

## Operating model

1. Register a bounded foundation and its assumptions/evidence.
2. Preserve its validation state; do not relabel a declared foundation as validated.
3. Add frontier items with a question, expanded scope, relation to the seed, rationale and estimated cost.
4. Select a finite affordable subset for the current cycle.
5. Execute through existing IMIA campaign/orchestrator adapters and existing operational policy.
6. Retain completed, failed, blocked and inconclusive outcomes; allow each to motivate new frontier items.
7. Verify each result independently and govern knowledge promotion separately.
8. Start another finite cycle with an updated frontier and budget.

## Research scope vs execution bounds

| Concern | BURA-Ω rule |
|---|---|
| Scope | May expand beyond the original problem |
| Compute/time/memory | Always finite; enforced by runtime/execution host |
| Per-cycle cost | Explicit finite budget |
| Per-cycle work | Explicit positive cycle limit |
| Evidence | Required for knowledge promotion, not for asking questions |
| Failure/contradiction | Retained as research inputs |
| External/sensitive/physical actions | Existing approval and safety controls remain in force |
| Claims | No automatic promotion, proof or truth assertion |

The current reference implementation selects affordable proposed items deterministically. It does not execute experiments, autonomously invent frontier items, meter wall-clock/CPU/memory, enforce sandboxing, authenticate evidence, or establish scientific truth. Those capabilities must be supplied by integrated adapters and runtime controls.

## Existing IMIA integration

BURA-Ω is additive. It is designed to compose with:

- `open_research_policy` for the separation of exploration, operational permission and knowledge acceptance.
- `adaptive_research` for finite-budget queues, task lineage and retention of failed outcomes.
- `open_ended_research_orchestrator` for injected question/hypothesis/experiment adapters and governed research cycles.
- TECT / proof registry / evidence registries for independent review and knowledge-state governance.

BURA-Ω does not duplicate those components or bypass their gates. The bounded foundation is a reference anchor; it is not a permanent fence around future questions.

## Acceptance criteria

- A foundation's identity, scope, assumptions and evidence references are retained and fingerprinted.
- Frontier items can explicitly describe scope expansion and their relationship to the seed.
- Invalid or duplicate items fail closed.
- A cycle never selects more than its configured task limit or cost budget.
- The frontier can contain questions outside the seed scope.
- Selection does not imply execution, evidence support, proof or knowledge promotion.
- No API or documentation equates open-ended scope with infinite computation.
