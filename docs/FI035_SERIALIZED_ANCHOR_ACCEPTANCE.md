# FI-035 — Serialize local policy state with external anchor acceptance

## Root cause / gap

FI-034 moved local-state validation before external anchor compare-and-swap.
However, a read-only preflight followed by a later local transaction still left
a time-of-check/time-of-use window: another writer could change the local head
after preflight but before this operation committed.

## Change

The orchestration now opens the policy-state SQLite database and acquires
`BEGIN IMMEDIATE` before inspecting the local head. It holds that write
reservation across external anchor observation/CAS and the local policy-head
write. Competing local writers therefore serialize behind the in-flight
operation and re-evaluate the resulting state instead of racing between
preflight and commit.

If the process exits after external CAS but before local commit, SQLite rolls
back the uncommitted local transaction and releases the lock; FI-033 exact
snapshot retry remains the recovery path.

## Regression test

The FI-035 test pauses the first real-anchor CAS while the local SQLite write
transaction is held. A second signed competing successor starts against the
same predecessor and same local database. After the first transaction commits,
the second must fail closed, and the external anchor must remain at the first
successor's exact head.

## Limits

This is same-host SQLite transaction serialization. It does not protect against
privileged restoration of the external anchor database, cross-host writers
using different local databases, storage-controller failure, or a malicious
adapter violating the monotonic-anchor contract. No formal proof or production
hardware-anchor attestation is claimed.
