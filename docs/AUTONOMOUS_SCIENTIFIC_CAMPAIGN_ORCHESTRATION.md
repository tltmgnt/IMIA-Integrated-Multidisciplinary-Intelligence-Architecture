# M48 — Autonomous Scientific Research Campaign Orchestration & End-to-End Assurance Ω

## Purpose

M48 introduces an adapter-neutral campaign ledger for coordinating the research lifecycle:

1. Research question
2. Hypothesis
3. Theory
4. Prediction
5. Experiment
6. Observation
7. Replication
8. Anomaly investigation
9. Evidence reconciliation
10. Governed claim decision

The orchestrator supplies deterministic task dependencies, explicit state transitions, artifact references, human-review gates, and a hash-linked event history.

## Execution contract

- Campaigns are created in DRAFT and explicitly started.
- A task becomes READY only when every declared dependency is COMPLETED.
- A task must be explicitly started before it can submit a completion artifact.
- Completion requires an artifact identifier, lowercase SHA-256 digest, and provenance reference.
- Experiment, observation, and replication tasks are marked as requiring external execution. This package does not execute those activities.
- Evidence reconciliation and claim decision require a review step. A submitted artifact remains AWAITING_REVIEW until an explicit reviewer decision is recorded.
- Review rejection blocks the task. Task failure fails the campaign.
- The ledger records events in an append-only, hash-linked sequence.

## Integration boundary

M48 defines a workflow contract, not a claim that M41–M47 services are connected or invoked. External components can be integrated through future adapters that translate their real outputs into artifact references and explicit task outcomes. A provenance reference and digest are declarations supplied by the caller; this module does not fetch or authenticate source artifacts.

## Scientific safeguards

- A completed workflow task is not proof of a theorem or scientific claim.
- A prediction is not an observation.
- A simulation is not empirical confirmation.
- Replication consistency is limited to the declared protocol and tolerance.
- A human-review approval records a governance decision; it does not establish truth.
- The orchestrator does not rank theories, select a winner, reject a theory, promote evidence, or automatically alter an external claim registry.

## Current limitations

- In-memory state only; process restart loses campaign state.
- No distributed locking, durable database, identity provider, artifact store, scheduler, or execution adapter.
- Reviewer identity and decision references are recorded but not authenticated.
- Hash chaining detects accidental or unsophisticated mutation only; it is not a signed, externally anchored audit.
- The linear default pipeline is a reference workflow and may be extended to branching DAGs in later milestones.

## Verification

The accompanying unittest module defines focused tests for lifecycle gates, dependency enforcement, artifact validation, review, failure handling, and audit integrity. Tests are authored but must be executed in the target repository/CI environment before any passing status is claimed.
