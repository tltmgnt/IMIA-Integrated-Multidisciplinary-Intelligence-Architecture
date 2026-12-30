# FI-025 — Free host-managed monotonic anchor adapter

## Implementation

`imia.approval_policy_file_anchor.SQLiteHostMonotonicAnchor` implements the
FI-024 `ApprovalPolicyMonotonicAnchor` protocol using Python's standard-library
SQLite support. It requires no paid service or additional runtime dependency.

The anchor must use a database file separate from the FI-023 approval-policy
state database. The adapter uses SQLite `BEGIN IMMEDIATE` to serialize writers,
checks the exact predecessor tuple, permits only a one-step sequence advance,
and commits the new head with `synchronous=FULL`. It stores one head per
trusted-root fingerprint and re-reads persisted state after process restart.
Where supported, the database file is created with owner-only permissions.

## Example

```python
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor
from imia.approval_policy_anchor import accept_policy_with_monotonic_anchor

anchor = SQLiteHostMonotonicAnchor("/var/lib/imia/approval-anchor.sqlite3")
result = accept_policy_with_monotonic_anchor(
    anchor=anchor,
    database="/var/lib/imia/approval-policy-state.sqlite3",
    snapshot=signed_snapshot,
    trusted_root_public_key=trusted_root_public_key,
    verification_time="2026-12-30T00:00:00Z",
    expected_anchor_sequence=0,
    expected_anchor_sha256=None,
)
```

The two paths must be different. Protect the anchor directory and its backups
with operating-system ownership and access controls. Back up the anchor through
a separately controlled process; restoring an old copy can roll it back.

## Threat model and limits

This is a free, self-hosted adapter for local deployments, integration, and
testing. It is **not** an independently tamper-proof or production anti-rollback
service. A privileged host administrator, filesystem attacker with write
access, or operator able to restore both anchor and policy-state backups can
replace or roll back the anchor. SQLite durability settings do not provide
trusted time, remote attestation, secure key custody, independent administrative
control, or hardware monotonic counters.

For stronger protection, place the anchor database on a separately administered
host or replace this adapter with a provider offering authenticated, durable,
rollback-resistant compare-and-swap. Do not infer production assurance from
these bounded tests.
