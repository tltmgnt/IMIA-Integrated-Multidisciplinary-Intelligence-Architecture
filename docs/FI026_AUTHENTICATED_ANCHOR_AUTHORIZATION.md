# FI-026 — Authenticated anchor capabilities and authorization

## Purpose

FI-025 supplies a free host-managed SQLite anchor. FI-026 adds an in-process
authorization facade that a host service can place in front of an FI-024
`ApprovalPolicyMonotonicAnchor`. It binds a verified principal to one root
fingerprint and an explicit set of operations.

## Provisioning

Provision a random bearer token of at least 32 UTF-8 bytes out of band. Store
only its SHA-256 digest in the credential registry; do not commit bearer tokens
or place them in logs. Grant only the required scopes:

- `read`: inspect the selected root's monotonic head.
- `advance`: perform compare-and-swap for the selected root.

Each principal also receives an explicit set of permitted root fingerprints.
There is no wildcard-root or administrator scope. Authentication compares
token digests using constant-time comparison. The registry re-checks the
credential and grant on every operation, so `revoke(principal)` invalidates
already-issued capabilities.

## Example

```python
import hashlib
from imia.approval_policy_anchor_auth import (
    AnchorAuthorizationRegistry, PrincipalCredential,
)
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

bearer = obtain_secret_from_host_secret_store()
root = trusted_root_fingerprint
registry = AnchorAuthorizationRegistry({
    "research-worker": PrincipalCredential(
        token_sha256=hashlib.sha256(bearer.encode("utf-8")).hexdigest(),
        scopes=frozenset({"read", "advance"}),
        root_fingerprints=frozenset({root}),
    )
})
anchor = SQLiteHostMonotonicAnchor("/var/lib/imia/approval-anchor.sqlite3")
capability = registry.authorize(
    principal="research-worker",
    bearer_token=bearer,
    root_fingerprint=root,
    anchor=anchor,
)
head = capability.read_head(root_fingerprint=root)
```

The bearer token is a capability secret. Protect it in the host's secret
manager or equivalent protected configuration, rotate it by replacing its
digest, and revoke compromised principals immediately.

## Trust boundary

This module is an authorization primitive, not a network service. It does not
provide TLS, remote identity proof, an OS login integration, process isolation,
secure secret storage, or protection against arbitrary code execution under
the service account. The host service must authenticate the caller, provision
the principal/token mapping securely, and never expose an unrestricted raw
anchor to untrusted callers. Anyone able to execute arbitrary code in the same
process may be able to inspect process memory or bypass this facade.

FI-026 does not make the FI-025 SQLite database rollback-resistant. It does not
create hardware-backed attestation, trusted time, or independent administrative
control. Production acceptance remains blocked pending a separately secured
service boundary and independently protected monotonic storage.
