# IMIA Milestone 231 — Six-Campaign Cycle Run Ledger

## Objective

Record a coordinated research-cycle run across all six Millennium Problem
campaigns, with per-campaign stage progression, blockers, artifact references,
and next actions.

## What the run records

- Allocation intake inherited from Milestone 230.
- Hypothesis/protocol review and preregistration.
- Experiment execution event records.
- Evidence and counterexample review.
- Independent reproduction.
- Human adjudication.
- Verified-learning feedback.

The run ledger accepts explicit, caller-supplied event records. Events must
identify the campaign, stage, timestamp with timezone, actor reference,
rationale, and artifact references where required. Human adjudication also
requires a reviewer reference.

## Gate behavior

- All six campaigns always appear in canonical order.
- A campaign without approved candidates remains blocked.
- Execution cannot advance unless preregistration has been recorded.
- A blocked or rejected stage prevents later stages from being counted.
- Events for one campaign do not advance another campaign.
- Full event completion is labeled pending external verification; references
  and reviewer IDs are not authenticated by this module.

## Result interpretation

The ledger is an auditable record of submitted events, not an experiment
executor. It cannot prove that an experiment actually ran, that an artifact
is authentic, that reproduction was independent, or that a human reviewer is
authorized. Those claims require external integrations and separate checks.

No mathematical proof is certified and no theorem state is changed:
`proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`,
`claim_state_mutated=False`.

## Synthetic tests

Twelve tests are authored for six-campaign coverage, empty queues, per-campaign
progress, preregistration gates, artifact requirements, reviewer requirements,
timezone handling, duplicate events, blocker behavior, full-cycle status,
proof-state invariants, and digest tampering. Test execution is not claimed.
