# Research engine integration v1

Schema: \`imia.agent-research-task-result.v1\`

## Purpose

Connect the adaptive research queue to two existing IMIA capabilities:
TGA-derived hypothesis generation (\`imia.hypothesis.generate_hypotheses\`) and
multi-role proposal execution (\`imia.agent_runtime.run_research\`).

## Integrated flow

1. \`enqueue_gap_hypotheses\` converts missing-node and missing-edge hypotheses
   produced by the existing TGA hypothesis generator into queued investigations.
2. The adaptive scheduler selects a task and marks it RUNNING.
3. \`execute_agent_research_task\` passes its question and caller-provided evidence
   identifiers to the existing research agent runtime.
4. The result preserves agent proposals and partial failure information.
5. \`proposal_follow_up_tasks\` turns proposals into separately queued review tasks.

## Epistemic and operational boundaries

- Hypothesis generator output remains proposed, not discovered fact.
- Agent output remains proposed, not verified knowledge.
- Evidence IDs are passed through the existing runtime, which checks membership
  against caller-supplied IDs; it does not authenticate or validate their support.
- Failed agent runs retain partial proposals and can still generate review tasks.
- This adapter does not execute arbitrary code, conduct physical experiments,
  promote claims, or establish scientific truth.
- Existing policy and safety controls remain independently applicable.

## Limitations

The adapter currently uses the existing fixed five-role agent runtime. It does not
claim autonomous agent creation, dynamic model selection, external data retrieval,
or fully autonomous experiment design. The proposal-to-follow-up step is explicit
and deterministic; a caller must decide when to enqueue those tasks in the plan.
