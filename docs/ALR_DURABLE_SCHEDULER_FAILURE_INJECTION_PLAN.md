# ALR Durable Scheduler — Failure Injection Plan

| Injection | Required observation | Safe disposition | Current status |
|---|---|---|---|
| Malformed request / missing identity | Validation rejects before append | INVALID; journal unchanged | Test reference exists; exact-head result pending |
| Unknown event type | Semantic replay rejects | QUARANTINED_READ_ONLY | Test reference exists; exact-head result pending |
| Mutate persisted event JSON | Digest/chain verification fails | QUARANTINED_READ_ONLY | Regression added; exact-head result pending |
| Hash-valid cancellation missing actor | Semantic event validation rejects | QUARANTINED_READ_ONLY | Regression added; exact-head result pending |
| Wrong prior/result digest | Replay rejects | QUARANTINED_READ_ONLY | Existing replay checks; exact-head result pending |
| Concurrent stale-head append | One writer succeeds; conflicting writer retries/rejects | No duplicate reservation | Concurrency regression exists; exact-head result pending |
| Disk full / read-only filesystem / SQLite busy | No false success; preserve recoverable evidence | RESOURCE_LIMIT or RECOVERY_REQUIRED | NOT_IMPLEMENTED |
| Partial write / process crash during append | Atomicity or explicit recovery requirement | RECOVERY_REQUIRED; no silent truncation | Pending fault adapter |
| Dependency/schema version change | Detect incompatible replay semantics | BLOCKED pending migration/revalidation | Migration coverage incomplete |
| Stale or jobless CI workflow | Record failed run and missing job evidence | BLOCKED; never PASS | Observed on current branch; automation enhancement pending |

Fault injection must preserve original database snapshots and minimized fixtures. Do not rewrite failed event history during recovery.
