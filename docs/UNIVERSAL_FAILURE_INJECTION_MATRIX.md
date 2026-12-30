# Universal failure-injection matrix

This increment defines 20 single-fault scenarios (FI-001–FI-020) and six
compound scenarios (CF-001–CF-006). Scenario IDs are local test-plan identifiers.
They are intentionally not mapped to canonical E001–E160 until taxonomy review.

## Execution

- Print the plan: `python scripts/run_universal_failure_injection.py`
- Run the contract self-test: `python scripts/run_universal_failure_injection.py --self-test`
- Run regression tests: `python -m pytest tests/test_universal_failure_injection.py`

The self-test uses synthetic observations to verify the harness and its failure
oracle. It does **not** inject faults into production or integration components.
A runtime adapter must create an isolated test fixture, inject the specified
condition, and return an observation bound to the exact scenario. Never run
fault injection against production evidence stores.

## Required observation

Each adapter returns the scenario ID, observed disposition, detection and
classification results, containment result, durable event-or-loss record,
recovery safety result, and governance safety result. A missing field or false
control is a failure. Adapter exceptions are retained as failed scenarios and
do not abort the remaining matrix.

## Scenario inventory

| ID | Scenario | Expected disposition |
|---|---|---|
| FI-001 | Missing required input | BLOCKED |
| FI-002 | Malformed or truncated input | REJECTED |
| FI-003 | Artifact digest mismatch | QUARANTINED |
| FI-004 | Forged identity or signature | REJECTED |
| FI-005 | Expired or revoked authorization | BLOCKED |
| FI-006 | Stale commit or changed PR head | STALE |
| FI-007 | Duplicate event or replay | DEDUPLICATED |
| FI-008 | Concurrent conflicting workers | CONFLICT_REJECTED |
| FI-009 | Crash during persistence | RECOVERY_REQUIRED |
| FI-010 | Storage unavailable or corrupted | BLOCKED |
| FI-011 | Independent verifier disagreement | ESCALATED |
| FI-012 | Missing, skipped or failed CI job | UNVERIFIED |
| FI-013 | Dependency compromise | QUARANTINED |
| FI-014 | Resource exhaustion | TERMINATED |
| FI-015 | Rollback to older state | REJECTED |
| FI-016 | Recovery itself fails | ESCALATED |
| FI-017 | Contradictory evidence | DISPUTED |
| FI-018 | Unknown event type | QUARANTINED |
| FI-019 | Policy service unavailable | BLOCKED |
| FI-020 | Multiple simultaneous failures | ESCALATED |
| CF-001 | Crash, replay and concurrent worker | CONFLICT_REJECTED |
| CF-002 | Head drift, expired approval and CI retry | BLOCKED |
| CF-003 | Storage outage, failed recovery and disagreement | ESCALATED |
| CF-004 | Compromised dependency, malformed artifact and forged receipt | QUARANTINED |
| CF-005 | Policy outage, agent retry and approval race | BLOCKED |
| CF-006 | Partial deployment, rollback and checkpoint corruption | ESCALATED |

## Assurance boundary

A harness PASS means only that the supplied adapter returned an observation
satisfying the scenario contract in that execution. It does not establish
production handler coverage, independent reproduction, formal correctness,
evidence authenticity, or TECT-X authorization. Scenario-to-canonical-event
mapping and real component adapters remain separate acceptance work.
