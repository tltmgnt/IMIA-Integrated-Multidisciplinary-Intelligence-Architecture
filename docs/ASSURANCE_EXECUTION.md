# Assurance Execution & Governance Ω

This milestone connects the persistent SQLite scheduler to the existing unified assurance controller.

## Execution path

1. `enqueue_pending(due=...)` reads the evidence lifecycle queue and current artifact versions.
2. A stable key derived from node, artifact version, evidence revision and due time makes repeated enqueue calls idempotent for that scheduled run.
3. `run_once(now=...)` atomically claims one due job.
4. The controller evaluates the node and its dependency closure.
5. The job records the controller report; transient exceptions release the lease for a delayed retry.

Blocked assessments are completed attempts, not approvals. The evidence lifecycle queue remains unresolved unless the controller's existing acceptance conditions pass. A later scheduled check uses a distinct due-time key.

## Governance boundary

The controller's existing metadata gate is the only decision gate here. The service explicitly reports `authenticated_authority=false` and `scientific_validation=false`. Reviewer allowlists and SQLite records do not authenticate a human or institution. This milestone does not grant autonomous authority to approve scientific claims or perform artifact recovery.

## Operational limits

This is a callable worker primitive, not a daemon. A caller must provide a trustworthy clock, invoke `run_once` repeatedly, choose deadlines and retry policy, and monitor failures. At-least-once execution remains possible: lease fencing protects job acknowledgments but cannot prevent stale handlers from causing external side effects. Handlers must remain idempotent. Job completion and scientific state mutation are not one atomic transaction.

## Tests

Authored tests cover queue-to-job scheduling, idempotent scheduling, distinct later checks, controller invocation, blocked outcomes and retry timing. Run:

```sh
python -m unittest discover -s tests -p 'test_assurance_execution.py'
python -m unittest discover -s tests -p 'test_assurance_scheduler.py'
```

Execution and CI status must be verified in the repository environment.
