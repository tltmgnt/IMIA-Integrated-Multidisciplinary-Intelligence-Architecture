# Runtime eventuality fault adapters

This increment connects four eventuality scenarios to the real
`ResearchEventStore` implementation using isolated temporary SQLite databases.

| Scenario | Runtime behavior exercised | Evidence boundary |
|---|---|---|
| FI-007 | Duplicate sequence/replay attempt is rejected; existing history remains unchanged. | Direct component test, not a distributed replay service test. |
| FI-008 | Two concurrent writers race for the same sequence; exactly one commits. | Local SQLite concurrency test, not multi-host coordination. |
| FI-009 | A SQLite trigger aborts the second insert in a batch; the transaction leaves no partial event history. | Deterministic transaction-abort test, not power-loss or process-kill testing. |
| FI-010 | Truncated stored JSON is detected; reconciliation recommends read-only quarantine and does not rewrite bytes. | Application-level corruption detection, not physical-media corruption testing. |

Run:

```bash
python -m pytest tests/test_eventuality_runtime_fault_adapters.py
```

These tests exercise the actual event-store API and persistence behavior. They
do not establish production fault tolerance, cross-process or multi-host
consensus, hardware durability under power loss, independent reproduction, or
formal correctness. The broader FI/CF matrix remains partially unimplemented
until each scenario is connected to a suitable isolated runtime adapter.
