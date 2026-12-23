# W3.18 — Campaign Rehydration and Evidence-Driven Continuation

## Purpose

W3.18 reconstructs typed campaign state from W3.17 JSON snapshots, validates
research lineage, reports interrupted work, and proposes evidence-linked
follow-ups. It does not execute work during recovery.

## Recovery contract

`load_and_restore_campaign(store, campaign_id, version=None)` first loads through W3.17's digest-verifying store, then calls `restore_campaign(payload)`. The latter returns `(campaign, report)`. A valid complete
snapshot returns a typed `ResearchCampaign`. Unsupported schemas, malformed
records, broken question → hypothesis → candidate → task lineage, invalid
event sequences, missing result references, or incomplete experiment
specifications fail closed and return no campaign plus actionable diagnostics.

Older snapshots that omit the full computational experiment specification
cannot safely reconstruct executable candidates. They are not guessed or
silently completed; the candidate must be explicitly re-registered.

## Interrupted work

Tasks persisted as `RUNNING` are reported as interrupted and require an
operator decision. Recovery does not change their status, rerun experiments,
or infer whether the external process completed. This version reports those
task IDs but deliberately provides no implicit resume operation.

## Evidence-linked follow-ups

`propose_follow_ups` creates suggestions from retained result outcomes and
optional evaluation records. Each proposal includes task/result/evaluation
references and remains unregistered. `accept_follow_up_proposal` requires
explicit caller acceptance and records the accepting operator and evidence
references. Acceptance only queues a follow-up; it does not execute it.

## Assurance boundaries

- A stored digest is checked by W3.17 on load; this module validates payload
  structure and semantic references, not storage authenticity.
- Replayed computational outputs remain scoped to the encoded finite problem.
- Follow-up questions are workflow suggestions, not generated scientific
  discoveries or accepted hypotheses.
- No automatic policy activation, knowledge promotion, or scientific-truth
  assertion occurs.
