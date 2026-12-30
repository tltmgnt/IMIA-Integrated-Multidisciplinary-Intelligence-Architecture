# FI-016 — failed approval recovery adapter

This test exercises the real `ApprovalRegistry.restore_verified_snapshot`
path. It corrupts a recovery snapshot after capture, verifies that restoration
rejects the invalid snapshot HMAC, and checks that the source registry's signed
history and approval state remain unchanged.

The test also confirms that a failed recovery does not itself authorize
consumption. The later expiry assertion is a separate lifecycle decision.

Run:

```bash
python -m pytest tests/test_eventuality_runtime_fault_adapters.py -k fi016
```

Evidence boundary: this is an in-process snapshot-validation failure test. It
does not simulate unavailable recovery infrastructure, process crashes,
cross-host failover, or operator escalation delivery. Those remain separate
runtime scenarios.
