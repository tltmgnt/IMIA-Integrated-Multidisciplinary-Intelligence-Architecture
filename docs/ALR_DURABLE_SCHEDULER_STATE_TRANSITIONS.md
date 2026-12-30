# ALR Durable Scheduler — State Transition Model

## Scope

This model governs scheduler reservations reconstructed from `ResearchEventStore`. It does not authorize physical execution or claim the full experiment lifecycle.

## Reservation lifecycle

```text
ABSENT --valid LAB_RESERVATION_CREATED--> RESERVED
RESERVED --valid LAB_RESERVATION_CANCELLED before starts_at--> CANCELLED
RESERVED --time >= starts_at--> RESERVED (cancellation prohibited)
CANCELLED --any cancellation retry--> CANCELLED (reject duplicate transition)
ANY --unknown event / malformed payload / digest mismatch--> QUARANTINED_READ_ONLY
```

## Preconditions and evidence

Creation requires a valid ScheduleRequest, future start time, unique experiment identity, non-empty idempotency key, request digest, and no instrument interval conflict. Cancellation requires an existing RESERVED record, non-empty reason and actor, timezone-aware cancellation timestamp strictly before the reservation start, matching prior reservation digest, and matching resulting reservation digest.

The event envelope is described by `schemas/alr_scheduler_event.schema.json`; scheduler-local event eventualities are described by `schemas/alr_durable_scheduler_eventualities.json`.

## Terminal and exception dispositions

- `CANCELLED`: durable cancellation event accepted and replayed.
- `QUARANTINED_READ_ONLY`: chain integrity or scheduler semantic replay fails; do not mutate the history.
- `CONFLICT`: idempotency, experiment identity, or instrument interval conflict.
- `INVALID`: request or event violates schema/preconditions.
- `BLOCKED`: authorization, physical dispatch, storage recovery, or operator-controlled replay is not implemented.

No state transition can infer authorization, verified measurement, independent reproduction, or scientific claim acceptance. Those remain external TECT-X and CampaignEvidenceRegistry responsibilities.
