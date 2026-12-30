"""FI-026 principal authentication and authorization for monotonic anchors.

This is an in-process capability boundary for a host service to place in front
of an FI-024 anchor adapter. It is not a network server, TLS implementation,
OS identity provider, or protection against code running as the service user.
"""
from __future__ import annotations

import hashlib
import hmac
import re
from collections.abc import Mapping
from dataclasses import dataclass
from threading import RLock
from typing import Any

from imia.approval_policy_anchor import (
    ApprovalPolicyAnchorError,
    ApprovalPolicyMonotonicAnchor,
)

_FINGERPRINT = re.compile(r"^[0-9a-f]{64}$")
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_ALLOWED_SCOPES = frozenset({"read", "advance"})


@dataclass(frozen=True)
class PrincipalCredential:
    """Credential metadata; only a SHA-256 token digest is stored."""

    token_sha256: str
    scopes: frozenset[str]
    root_fingerprints: frozenset[str]


class AnchorAuthorizationRegistry:
    """Authenticate bearer tokens and issue root- and scope-limited capabilities.

    Provision token digests out of band. Never place bearer tokens in this
    registry or in source control. Re-checking the credential on every
    operation makes revocation and credential rotation effective for existing
    capability objects.
    """

    def __init__(self, credentials: Mapping[str, PrincipalCredential]) -> None:
        self._lock = RLock()
        normalized: dict[str, PrincipalCredential] = {}
        for principal, record in credentials.items():
            if not isinstance(principal, str) or not principal.strip():
                raise ValueError("principal identifiers must be non-empty strings")
            if not isinstance(record, PrincipalCredential):
                raise TypeError("credential records must be PrincipalCredential values")
            if not isinstance(record.token_sha256, str) or not _DIGEST.fullmatch(
                record.token_sha256
            ):
                raise ValueError("token_sha256 must be a lowercase SHA-256 digest")
            if (
                not isinstance(record.scopes, frozenset)
                or not record.scopes
                or not record.scopes <= _ALLOWED_SCOPES
            ):
                raise ValueError(
                    "credential scopes must be a non-empty subset of read, advance"
                )
            if (
                not isinstance(record.root_fingerprints, frozenset)
                or not record.root_fingerprints
                or any(
                    not isinstance(root, str) or not _FINGERPRINT.fullmatch(root)
                    for root in record.root_fingerprints
                )
            ):
                raise ValueError("root_fingerprints must contain SHA-256 fingerprints")
            normalized[principal] = record
        self._credentials = normalized

    @staticmethod
    def token_digest(token: str) -> str:
        if not isinstance(token, str):
            raise ApprovalPolicyAnchorError("bearer token must be a string")
        try:
            encoded = token.encode("utf-8")
        except UnicodeEncodeError:
            raise ApprovalPolicyAnchorError("bearer token must be valid UTF-8 text") from None
        if len(encoded) < 32:
            raise ApprovalPolicyAnchorError(
                "bearer token must contain at least 32 UTF-8 bytes"
            )
        return hashlib.sha256(encoded).hexdigest()

    def authorize(
        self,
        *,
        principal: str,
        bearer_token: str,
        root_fingerprint: str,
        anchor: ApprovalPolicyMonotonicAnchor,
    ) -> AuthorizedMonotonicAnchor:
        if not isinstance(anchor, ApprovalPolicyMonotonicAnchor):
            raise TypeError("anchor must implement read_head and compare_and_swap")
        token_sha256 = self.token_digest(bearer_token)
        self._require_digest(
            principal=principal,
            token_sha256=token_sha256,
            operation=None,
            root_fingerprint=root_fingerprint,
        )
        return AuthorizedMonotonicAnchor(
            registry=self,
            principal=principal,
            token_sha256=token_sha256,
            root_fingerprint=root_fingerprint,
            anchor=anchor,
        )

    def revoke(self, principal: str) -> None:
        """Revoke a principal; all previously issued capabilities fail closed."""
        with self._lock:
            self._credentials.pop(principal, None)

    def _require_digest(
        self,
        *,
        principal: str,
        token_sha256: str,
        operation: str | None,
        root_fingerprint: str,
    ) -> None:
        with self._lock:
            self._require_digest_locked(
                principal=principal,
                token_sha256=token_sha256,
                operation=operation,
                root_fingerprint=root_fingerprint,
            )

    def _require_digest_locked(
        self,
        *,
        principal: str,
        token_sha256: str,
        operation: str | None,
        root_fingerprint: str,
    ) -> None:
        if not isinstance(principal, str) or not principal.strip():
            raise ApprovalPolicyAnchorError("anchor authentication failed")
        if not isinstance(root_fingerprint, str) or not _FINGERPRINT.fullmatch(
            root_fingerprint
        ):
            raise ApprovalPolicyAnchorError("authorization root fingerprint is invalid")
        record = self._credentials.get(principal)
        if record is None or not hmac.compare_digest(
            token_sha256, record.token_sha256
        ):
            raise ApprovalPolicyAnchorError("anchor authentication failed")
        if root_fingerprint not in record.root_fingerprints:
            raise ApprovalPolicyAnchorError("principal is not authorized for this root")
        if operation is not None and operation not in record.scopes:
            raise ApprovalPolicyAnchorError(
                f"principal is not authorized for anchor operation: {operation}"
            )


class AuthorizedMonotonicAnchor:
    """FI-024 protocol facade bound to one authenticated principal and root."""

    def __init__(
        self,
        *,
        registry: AnchorAuthorizationRegistry,
        principal: str,
        token_sha256: str,
        root_fingerprint: str,
        anchor: ApprovalPolicyMonotonicAnchor,
    ) -> None:
        if not isinstance(anchor, ApprovalPolicyMonotonicAnchor):
            raise TypeError("anchor must implement read_head and compare_and_swap")
        self._anchor = anchor
        self._registry = registry
        self._principal = principal
        # Keep only the digest in the capability, not the plaintext bearer token.
        self._token_sha256 = token_sha256
        self._root_fingerprint = root_fingerprint

    def _check(self, operation: str, root_fingerprint: str) -> None:
        if root_fingerprint != self._root_fingerprint:
            raise ApprovalPolicyAnchorError(
                "capability cannot be used for a different root fingerprint"
            )
        self._registry._require_digest(
            principal=self._principal,
            token_sha256=self._token_sha256,
            operation=operation,
            root_fingerprint=root_fingerprint,
        )

    def read_head(self, *, root_fingerprint: str) -> Mapping[str, Any]:
        with self._registry._lock:
            self._check("read", root_fingerprint)
            return self._anchor.read_head(root_fingerprint=root_fingerprint)

    def compare_and_swap(
        self,
        *,
        root_fingerprint: str,
        expected_sequence: int,
        expected_snapshot_sha256: str | None,
        new_sequence: int,
        new_snapshot_sha256: str,
    ) -> bool:
        with self._registry._lock:
            self._check("advance", root_fingerprint)
            return self._anchor.compare_and_swap(
                root_fingerprint=root_fingerprint,
                expected_sequence=expected_sequence,
                expected_snapshot_sha256=expected_snapshot_sha256,
                new_sequence=new_sequence,
                new_snapshot_sha256=new_snapshot_sha256,
            )
