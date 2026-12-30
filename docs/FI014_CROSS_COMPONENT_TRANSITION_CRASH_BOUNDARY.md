# FI-014 — Persisted intent across approval/event-store boundaries

## Failure window

The TECT approval registry and ResearchEventStore use separate durable
authorities and do not share one atomic transaction. Previously, the lifecycle
constructed an authorization-intent event in memory, consumed the one-time
approval, and only then appended the intent and terminal event together. A
process interruption after approval consumption but before that append could
leave a durable consumed-approval receipt without a corresponding event-store
intent or transition.

## Repair

The lifecycle now appends and commits the authorization-intent event before
calling `ApprovalRegistry.consume`. The terminal transition or authorization
failure is appended separately after the consumption outcome is known.

This establishes an observable journal marker before the irreversible
one-time-consumption operation. It does not create a distributed transaction
across the two databases.

## Crash behavior

- Crash before intent commit: approval consumption has not been attempted.
- Crash after intent commit but before consumption: the durable intent remains.
- Crash after consumption but before terminal event: the durable intent and
  consumed approval remain separately observable.
- Recovery treats an unresolved intent as ambiguous and blocks automatic
  retry. It does not infer a committed claim transition and requires manual
  reconciliation and a newly issued independent approval.

The regression test injects process-interruption semantics by raising
`SystemExit` immediately after the real approval-consumption operation returns.
It verifies the intent is already durable, no transition event exists, the
approval remains consumed, replay leaves the claim unchanged, and recovery
blocks retry. This is a deterministic boundary test, not an operating-system
power-loss or storage-controller failure simulation.

## Assurance boundary

The two stores remain non-atomic. A durable intent improves detectability and
prevents an unjournaled consume window; it does not guarantee terminal-event
delivery during storage outage. If terminal append fails, the system must
remain blocked for reconciliation. No evidence promotion or scientific-truth
claim is made.
