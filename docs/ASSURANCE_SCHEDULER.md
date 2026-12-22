# Persistent Assurance Scheduler Ω

Local SQLite job ledger for scheduling assurance work. Enqueue with a stable key and due time (Unix seconds); claim a due job with a time-limited token; finish or retry using the current unexpired token. Claims use an immediate transaction. Expired leases can be reclaimed. Use a distinct key for each node/version/revalidation event.

This is an at-least-once scheduling primitive, not a continuously running service. It is not yet wired into the recovery worker or evidence expiration lifecycle. Callers must implement the job handler, clock, scheduling policy, retry limits, and monitoring. Completion fencing protects the ledger only: a stale worker can still cause external side effects. Handlers must be idempotent or use their own transactional fencing. No authenticated governance authority, lease renewal, distributed consensus, or atomic recovery is provided.

## Validation
Run `python -m unittest discover -s tests -p test_assurance_scheduler.py` in the installed project environment. Tests cover persistence, key collisions, due times, lease expiry, stale acknowledgments, retries and two connections. Tests are authored; execution and CI must be verified separately.
