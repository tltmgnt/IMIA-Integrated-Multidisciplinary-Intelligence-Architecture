# Runtime eventuality fault adapters

This increment connects eventuality scenarios to real runtime components using isolated temporary SQLite databases: `ResearchEventStore`, `ApprovalRegistry`, and `DurableApprovalConsumptionGuard`.

| Scenario | Runtime behavior exercised | Evidence boundary |
|---|---|---|
| FI-007 | Duplicate sequence/replay attempt is rejected; existing history remains unchanged. | Direct component test, not a distributed replay service test. |
| FI-008 | Two concurrent writers race for the same sequence; exactly one commits. | Local SQLite concurrency test, not multi-host coordination. |
| FI-009 | A SQLite trigger aborts the second insert in a batch; the transaction leaves no partial event history. | Deterministic transaction-abort test, not power-loss or process-kill testing. |
| FI-010 | Truncated stored JSON is detected; reconciliation recommends read-only quarantine and does not rewrite bytes. | Application-level corruption detection, not physical-media corruption testing. |
| FI-005 | Expired and revoked approvals are rejected by the real approval registry. | Isolated registry lifecycle test; not a test of external identity-provider availability. |
| FI-019 | Durable policy-store lookup failure and approver-policy callback failure block consumption/issuance. | Injected local exceptions; not an outage test against a deployed policy service. |

Run:

```bash
python -m pytest tests/test_eventuality_runtime_fault_adapters.py
```

These tests exercise actual component APIs and persistence behavior. FI-008 is local SQLite concurrency, not multi-host consensus. FI-009 is a deterministic transaction abort, not a power-loss simulation. FI-010 is application-level JSON corruption, not physical-media corruption. FI-019 injects exceptions at local boundaries, not a deployed policy-service outage. They do not establish production fault tolerance, external identity-provider behavior, independent reproduction, or formal correctness. The broader FI/CF matrix remains partially unimplemented until each scenario is connected to a suitable isolated runtime adapter.
