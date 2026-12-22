# Milestone 12 — Autonomous Scientific Discovery Assurance Integration Ω

## Objective

Connect the Milestone 11 discovery excellence gate to scheduled assurance execution. A completed queue job is an operational event, not scientific acceptance.

## Execution protocol

1. Claim a due scheduler job using its lease and fencing mechanism.
2. Run metadata, dependency, evidence-expiration, and local reproduction checks with `resolve=False`.
3. Keep the evidence queue unresolved if metadata assurance is blocked.
4. Obtain a versioned scientific dossier from the configured dossier provider.
5. Evaluate the dossier using the Milestone 11 hard gates and a trusted external authority verifier.
6. Record INCONCLUSIVE and keep the queue unresolved if any gate fails or a required integration is absent.
7. Only after all discovery gates pass, rerun metadata assurance at the resolution boundary with `resolve=True`.
8. Mark the result SUPPORTED only if the resolution report confirms `queue_resolved=True`.
9. Persist metadata, discovery, and resolution reports in the scheduler job result.

## Safety and epistemic boundaries

- Missing dossier provider or authority verifier fails closed.
- Scheduler completion never implies scientific acceptance.
- The discovery score measures dossier gate completion, not probability of truth.
- Metadata acceptance is not a substitute for independent scientific verification.
- Production authority verification must validate identity, signatures, scope, revocation, and auditability.
- At-least-once execution remains possible; callbacks and side effects must be idempotent.
- Queue resolution is withheld unless both discovery gates and the final metadata recheck pass.

## Validation

```sh
python -m unittest discover -s tests -p 'test_discovery_quality_gate.py'
python -m unittest discover -s tests -p 'test_assurance_execution.py'
python -m unittest discover -s tests -p 'test_assurance_scheduler.py'
python -m unittest discover -s tests -p 'test_discovery_assurance_integration.py'
```

Integration tests cover supported acceptance, missing authority, failed replication, blocked metadata, and transient dossier-provider failure. Passing tests demonstrates software behavior only; it does not validate a scientific claim.
