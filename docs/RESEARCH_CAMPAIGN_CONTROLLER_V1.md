# W3.16 — Autonomous Research Campaign Controller v1

Schema: `imia.research-campaign.v1`

## Purpose

W3.16 composes the existing W3.10–W3.15 components into a bounded campaign
lifecycle with explicit question/hypothesis/candidate registration, deterministic
selection, supported experiment execution and replay, outcome evaluation,
candidate reassessment, and policy review-gate submission.

## Integrated path

1. Register a research question and one or more hypotheses explicitly.
2. Register experiment candidates linked to those hypotheses. Candidate
   assumptions, variables, outcomes, measurements and heuristic assessments
   remain caller-supplied.
3. Rank candidates using W3.13 and enqueue one eligible candidate into the
   W3.10 research plan.
4. Select an affordable queued task. If higher-priority existing work wins,
   return DEFERRED_BY_EXISTING_QUEUE_PRIORITY without changing campaign state.
   Execute only the campaign candidate when it is the scheduler's selection,
   through W3.12's bounded-integer engine, including replay and failure retention.
5. Evaluate the retained outcome through W3.14. Missing forecasts remain
   NOT_EVALUABLE; explicit forecasts are scored.
6. Supply revised candidate assessments explicitly to reprioritize future work.
7. Submit paired policy benchmark observations to W3.15. A pass is review
   eligibility only.

## API

- `create_campaign`
- `register_question`, `register_hypothesis`, `register_candidate`
- `rank_and_enqueue`, `execute_next`, `evaluate_result`
- `reprioritize_with_explicit_assessments`
- `review_policy_change`

The campaign state carries the adaptive research plan, registered objects,
experiment results, evaluation records, policy-review outputs and ordered
lifecycle events. Failed executions remain in the plan and campaign results.
Candidate serialization includes the complete computational specification so
persistent snapshots retain the encoded problem needed for explicit rehydration.

## Boundaries and limitations

- This controller does not generate research questions or hypotheses from
  natural language. Registration and scientific framing are explicit inputs.
- Only W3.12's existing deterministic bounded-integer computational experiment
  family is executable. It does not execute arbitrary code, stochastic
  simulations, external retrieval, laboratory or physical experiments.
- Candidate rankings are caller-assessed heuristics, not calibrated
  probabilities or measured information gain. Reprioritization requires
  explicit new assessments; a single result does not automatically retrain
  the ranking policy.
- Forecast evaluation requires caller-supplied probability distributions.
  W3.15 policy review requires caller-supplied paired benchmark observations.
- Campaign events are ordered in-memory state, not durable, tamper-proof
  storage. Persistence, concurrency, authentication and access control remain
  external responsibilities.
- A reproduced computational result is scoped to its encoded problem and
  execution environment. It is not independent scientific replication,
  formal proof, empirical validation or scientific truth.
- A policy gate pass is ELIGIBLE_FOR_INDEPENDENT_REVIEW, never deployment
  approval or policy activation. No knowledge or policy is automatically
  promoted.

## Validation

Eleven regression tests are included for registration and lineage, invalid
references, selection/budget integration, successful execution, retained
execution failure, missing and explicit forecasts, policy review, explicit
reprioritization, ordered events and queue-priority deferral. Tests and CI must be run against the
committed branch before any passing status is claimed.
