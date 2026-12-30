# FI-024 — External monotonic approval-policy anchor contract

## Problem

FI-023 compares SQLite state with a separately retained pin, but does not define
a callable interface for a host-provided independent monotonic store. A crash
between updating the local database and persisting the external pin also needs a
deterministic recovery path.

## Design

`ApprovalPolicyMonotonicAnchor` defines a read-head and atomic compare-and-swap
contract scoped by the fingerprint of the configured Ed25519 root.
`accept_policy_with_monotonic_anchor` verifies the signed successor, advances
the external anchor first, then commits the local SQLite head. If a crash occurs
after external advancement, retrying the exact same signed snapshot recognizes
the target anchor head and completes the local commit. Any divergent anchor or
local state fails closed.

The fake anchor in tests is strictly a test double. A production adapter must
provide atomic durable compare-and-swap, authentication, authorization, audit,
availability controls, and rollback resistance appropriate to the threat model.

## Boundaries

This PR supplies a protocol and orchestration, not a TPM/KMS/cloud implementation
or attestation that any real anchor is configured. It does not establish trusted
time, root-owner identity, secure key custody, distributed consensus, or
cross-region availability. CI tests prove only the bounded protocol behavior.
