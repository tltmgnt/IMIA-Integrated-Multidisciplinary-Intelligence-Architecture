# IMIA-ALR Durable Laboratory Scheduler

**Status:** durable scheduling implementation increment; CI and independent review required. This software does not dispatch instruments or authorize physical work.

## Architecture

`imia.alr_durable_scheduler.DurableExperimentScheduler` uses the existing `ResearchEventStore` from `imia.research_event_store`. It does not introduce a second SQLite schema, reservation table, event journal, or evidence registry.

Each laboratory receives an isolated event-store session:

`imia-alr-lab-scheduler:{lab_id}`

The canonical event stream contains:

- `LAB_RESERVATION_CREATED`: complete normalized reservation, idempotency key, and request digest.
- `LAB_RESERVATION_CANCELLED`: experiment ID, prior reservation digest, resulting state digest, actor, reason, and cancellation time.

Current reservations are reconstructed from the verified append-only history on every read and mutation. A process restart therefore does not discard reservations.

## Concurrency and idempotency

The scheduler uses optimistic concurrency over the event store's atomic sequence/head append:

1. Read and verify the event stream.
2. Replay the current reservations.
3. Check experiment uniqueness and overlapping instrument intervals.
4. Construct the next event using the current sequence and head digest.
5. Atomically append it through `ResearchEventStore.append_event`.
6. If another writer advanced the head, reload and re-evaluate before retrying.

This ensures two concurrent schedulers cannot both commit conflicting reservations against the same event head. A losing writer replays the winner's reservation and returns a resource conflict. Repeated append races are bounded and surface `SchedulerConcurrencyError`.

Every submission requires an idempotency key. Repeating the same key and identical normalized request returns the existing reservation. Reusing a key for different request content is rejected. A different key cannot reserve an already-reserved experiment ID. During replay, the scheduler recomputes the request digest from the normalized reservation fields and quarantines a history whose stored digest does not match those fields.

Intervals are UTC-normalized and half-open: adjacent reservations can share an instrument; overlapping intervals cannot. New reservations must begin strictly after the supplied scheduling time.

## Cancellation and recovery

Cancellation is an append-only event, not an in-place mutation. It is permitted only while the reservation is `RESERVED` and before its start time. Replay validates the prior digest and resulting state digest.

A malformed event, unknown event type, invalid transition, broken chain, or inconsistent event-store head fails closed. The scheduler reports or raises a quarantine condition and does not rewrite, truncate, repair, or choose a source of truth.

## Security and operational boundaries

- The event store's hash chain provides tamper-evident consistency relative to its retained head; it is not a digital signature or an external immutable trust anchor.
- The event store's SQLite transaction and head checks provide single-database writer serialization. Multi-host deployments must use a supported shared transactional database/service; do not place SQLite on an unvalidated network filesystem.
- Laboratory IDs and event-store database access must be governed by the host. This module does not provide tenant authentication or authorization.
- Idempotency keys are persisted in event payloads; callers must generate high-entropy, non-secret identifiers and avoid embedding credentials.
- Reservations are resource plans only. They do not trigger execution, reserve hardware at the vendor level, or establish physical availability.
- Cancellation does not stop a running instrument. Emergency stop and physical interlocks remain independent hardware responsibilities.
- Human authorization receipts are not consumed by this scheduler. A separate host-governed approval service must durably authorize any consequential physical action.
- No scientific validity or physical measurement claim follows from a reservation or clean event history.

## Verification

Focused suite:

`python -m pytest -q tests/test_alr_durable_scheduler.py tests/test_research_event_store.py`

Tests cover restart/replay, reservation conflicts, non-overlap, idempotent retries, key misuse, duplicate experiment IDs, durable cancellation, cancellation timing, future-start constraints, semantic request-digest mismatch quarantine, unknown-event quarantine, concurrent conflicting submissions, and lab isolation.

The workflow extends the existing ALR CI gate to compile the durable scheduler and run both scheduler and event-store tests. Exact-head CI results are the acceptance criterion for this software increment; green tests do not certify a physical laboratory.

## Next

1. Add durable one-time authorization receipt consumption with trusted key lifecycle and rollback resistance.
2. Bind schedule and approval transitions to the existing canonical event taxonomy after independent classification.
3. Add durable experiment lifecycle orchestration with explicit preflight, ready, running, paused, failed, aborted, and completed transitions.
4. Integrate vendor drivers only after device-specific safety cases, command allowlists, and isolated simulators are reviewed.
5. Validate with hardware-in-the-loop tests, independent safety review, and laboratory replication before any physical deployment.
