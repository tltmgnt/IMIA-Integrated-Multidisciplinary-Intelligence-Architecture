"""SQLite-backed one-time approval consumption guard.

Optional receipt authentication protects durable receipts from undetected edits by
a storage owner. The HMAC key is supplied by the host and is never persisted here.
Without a key, legacy integrity-check-only behavior remains available.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import sqlite3
from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


class RevokedReceiptKeyError(sqlite3.DatabaseError):
    """A receipt references a key explicitly revoked by host policy."""


class ApprovalPolicyVersionError(PermissionError):
    """The loaded approval-policy snapshot does not match the host requirement."""

    def __init__(self, status: str) -> None:
        self.status = status
        super().__init__(status)


@dataclass(frozen=True)
class ReceiptLookupVerification:
    """Explicit result of the guard's authoritative receipt verification."""

    status: str
    receipt: Mapping[str, object] | None
    verification_method: str
    receipt_version: int | None = None
    key_id: str | None = None
    policy_version: int | None = None
    required_policy_version: int | None = None


class DurableApprovalConsumptionGuard:
    """Serialize one-time approval consumption through a shared SQLite database."""

    def __init__(
        self,
        database: str | Path,
        *,
        timeout: float = 5.0,
        receipt_signing_key: bytes | None = None,
        receipt_key_id: str = "default",
        receipt_verification_keys: Mapping[str, bytes] | None = None,
        revoked_receipt_key_ids: Iterable[str] = (),
        receipt_policy_version: int | None = None,
        receipt_policy: Any | None = None,
    ) -> None:
        if not isinstance(database, (str, Path)) or not str(database).strip():
            raise ValueError("database path is required")
        if (isinstance(timeout, bool) or not isinstance(timeout, (int, float))
                or not math.isfinite(timeout) or timeout <= 0):
            raise ValueError("timeout must be a positive finite number")
        if receipt_signing_key is not None and (
            not isinstance(receipt_signing_key, bytes) or len(receipt_signing_key) < 32
        ):
            raise ValueError("receipt_signing_key must contain at least 32 bytes")
        if not isinstance(receipt_key_id, str) or not receipt_key_id.strip():
            raise ValueError("receipt_key_id must be non-empty")
        self.database = Path(database)
        self.timeout = float(timeout)
        if receipt_verification_keys is not None and not isinstance(receipt_verification_keys, Mapping):
            raise TypeError("receipt_verification_keys must be a mapping")
        verification_keys = dict(receipt_verification_keys or {})
        for key_id, key in verification_keys.items():
            if not isinstance(key_id, str) or not key_id.strip():
                raise ValueError("verification key IDs must be non-empty strings")
            if not isinstance(key, bytes) or len(key) < 32:
                raise ValueError("each verification key must contain at least 32 bytes")
        if receipt_signing_key is not None:
            existing = verification_keys.get(receipt_key_id)
            if existing is not None and not hmac.compare_digest(existing, receipt_signing_key):
                raise ValueError("active signing key conflicts with verification key ring")
            verification_keys[receipt_key_id] = receipt_signing_key
        if isinstance(revoked_receipt_key_ids, (str, bytes)):
            raise TypeError("revoked_receipt_key_ids must be an iterable of key IDs")
        revoked = frozenset(revoked_receipt_key_ids)
        if any(not isinstance(key_id, str) or not key_id.strip() for key_id in revoked):
            raise ValueError("revoked key IDs must be non-empty strings")
        if receipt_signing_key is not None and receipt_key_id in revoked:
            raise ValueError("active signing key cannot be revoked")
        if receipt_policy is not None:
            from imia.approval_policy import VerifiedApprovalPolicy
            if not isinstance(receipt_policy, VerifiedApprovalPolicy):
                raise TypeError("receipt_policy must be a VerifiedApprovalPolicy")
            if receipt_policy_version is not None and receipt_policy_version != receipt_policy.sequence:
                raise ValueError("receipt_policy_version conflicts with verified receipt_policy")
            if receipt_key_id != receipt_policy.active_receipt_key_id:
                raise ValueError("active receipt key is not authorized by verified receipt policy")
            configured_ids = set(verification_keys)
            if not configured_ids.issubset(receipt_policy.allowed_receipt_key_ids):
                raise ValueError("receipt verification key is not authorized by verified receipt policy")
            if configured_ids & receipt_policy.revoked_receipt_key_ids:
                raise ValueError("receipt verification key is revoked by verified receipt policy")
            if receipt_policy.active_receipt_key_id in receipt_policy.revoked_receipt_key_ids:
                raise ValueError("active receipt key is revoked by verified receipt policy")
            if revoked and revoked != set(receipt_policy.revoked_receipt_key_ids):
                raise ValueError("revoked key IDs conflict with verified receipt policy")
            revoked = receipt_policy.revoked_receipt_key_ids
            receipt_policy_version = receipt_policy.sequence
        if (receipt_policy_version is not None and
                (isinstance(receipt_policy_version, bool)
                 or not isinstance(receipt_policy_version, int)
                 or receipt_policy_version < 0)):
            raise ValueError("receipt_policy_version must be a non-negative integer")
        self._receipt_policy_version = receipt_policy_version
        self._receipt_signing_key = receipt_signing_key
        self._receipt_key_id = receipt_key_id
        self._receipt_verification_keys = verification_keys
        self._revoked_receipt_key_ids = revoked
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            connection.execute("PRAGMA synchronous = FULL")
            connection.execute(
                """CREATE TABLE IF NOT EXISTS consumed_approvals (
                    approval_id TEXT PRIMARY KEY,
                    request_digest TEXT NOT NULL,
                    consumer_id TEXT NOT NULL,
                    consumed_at REAL NOT NULL,
                    receipt_version INTEGER NOT NULL DEFAULT 0,
                    receipt_key_id TEXT,
                    receipt_mac TEXT
                )"""
            )
            columns = {
                row[1] for row in connection.execute(
                    "PRAGMA table_info(consumed_approvals)"
                )
            }
            # In-place, additive migration: existing receipts remain explicitly v0.
            if "receipt_version" not in columns:
                connection.execute(
                    "ALTER TABLE consumed_approvals ADD COLUMN "
                    "receipt_version INTEGER NOT NULL DEFAULT 0"
                )
            if "receipt_key_id" not in columns:
                connection.execute(
                    "ALTER TABLE consumed_approvals ADD COLUMN receipt_key_id TEXT"
                )
            if "receipt_mac" not in columns:
                connection.execute(
                    "ALTER TABLE consumed_approvals ADD COLUMN receipt_mac TEXT"
                )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database, timeout=self.timeout)
        connection.execute(f"PRAGMA busy_timeout = {int(self.timeout * 1000)}")
        connection.execute("PRAGMA synchronous = FULL")
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @staticmethod
    def _receipt_payload(
        approval_id: str, request_digest: str, consumer_id: str, consumed_at: float,
        key_id: str,
    ) -> dict[str, object]:
        return {
            "schema": "imia.durable-approval-receipt.v1",
            "approval_id": approval_id,
            "request_digest": request_digest,
            "consumer_id": consumer_id,
            "consumed_at": float(consumed_at),
            "key_id": key_id,
        }

    def _mac(self, payload: dict[str, object]) -> str:
        assert self._receipt_signing_key is not None
        return hmac.new(
            self._receipt_signing_key, _canonical(payload), hashlib.sha256,
        ).hexdigest()

    def _decode_row(self, row: tuple[object, ...]) -> dict[str, object]:
        approval_id, request_digest, consumer_id, consumed_at, version, key_id, mac = row
        if version == 0:
            if key_id is not None or mac is not None:
                raise sqlite3.DatabaseError("legacy approval receipt has unexpected authentication fields")
            if self._receipt_signing_key is not None or self._receipt_verification_keys:
                raise sqlite3.DatabaseError("unauthenticated legacy approval receipt rejected")
        elif version == 1:
            if key_id in self._revoked_receipt_key_ids:
                raise RevokedReceiptKeyError(f"approval receipt key is revoked: {key_id}")
            verification_key = self._receipt_verification_keys.get(key_id)
            if verification_key is None or not isinstance(mac, str):
                if self._receipt_signing_key is None and not self._receipt_verification_keys:
                    raise sqlite3.DatabaseError(
                        "authenticated approval receipt requires its verification key"
                    )
                raise sqlite3.DatabaseError("approval receipt key identity is unavailable or mismatched")
            payload = self._receipt_payload(
                str(approval_id), str(request_digest), str(consumer_id),
                float(consumed_at), str(key_id),
            )
            expected_mac = hmac.new(verification_key, _canonical(payload), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(expected_mac, mac):
                raise sqlite3.DatabaseError("approval receipt authentication failed")
        else:
            raise sqlite3.DatabaseError("unsupported approval receipt version")
        return {
            "approval_id": approval_id,
            "request_digest": request_digest,
            "consumer_id": consumer_id,
            "consumed_at": consumed_at,
        }

    def consume(
        self,
        approval_id: str,
        *,
        request_digest: str,
        consumer_id: str,
        consumed_at: float,
        required_policy_version: int | None = None,
    ) -> dict[str, object]:
        """Atomically claim an approval ID once across independent instances."""
        if not isinstance(approval_id, str) or not approval_id.strip():
            raise ValueError("approval_id is required")
        if (required_policy_version is not None and
                (isinstance(required_policy_version, bool)
                 or not isinstance(required_policy_version, int)
                 or required_policy_version < 0)):
            raise ValueError("required_policy_version must be a non-negative integer")
        if required_policy_version is not None:
            if self._receipt_policy_version is None:
                raise ApprovalPolicyVersionError("POLICY_VERSION_UNAVAILABLE")
            if self._receipt_policy_version < required_policy_version:
                raise ApprovalPolicyVersionError("STALE_POLICY_SNAPSHOT")
            if self._receipt_policy_version > required_policy_version:
                raise ApprovalPolicyVersionError("POLICY_VERSION_MISMATCH")
        if self._receipt_verification_keys and self._receipt_signing_key is None:
            raise PermissionError("verification-only keyring cannot consume approvals")
        if (not isinstance(request_digest, str) or len(request_digest) != 64
                or any(ch not in "0123456789abcdef" for ch in request_digest)):
            raise ValueError("request_digest must be a lowercase SHA-256 digest")
        if not isinstance(consumer_id, str) or not consumer_id.strip():
            raise ValueError("consumer_id is required")
        if (isinstance(consumed_at, bool) or not isinstance(consumed_at, (int, float))
                or not math.isfinite(consumed_at)):
            raise ValueError("consumed_at must be finite")

        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                """SELECT approval_id, request_digest, consumer_id, consumed_at,
                          receipt_version, receipt_key_id, receipt_mac
                   FROM consumed_approvals WHERE approval_id = ?""",
                (approval_id,),
            ).fetchone()
            if existing is not None:
                receipt = self._decode_row(existing)
                same_request = receipt["request_digest"] == request_digest
                return {
                    "allowed": False,
                    "decision": (
                        "APPROVAL_ALREADY_CONSUMED" if same_request
                        else "APPROVAL_ID_CONFLICT"
                    ),
                    "approval_id": approval_id,
                }

            version = 1 if self._receipt_signing_key is not None else 0
            key_id = self._receipt_key_id if version == 1 else None
            mac = None
            if version == 1:
                mac = self._mac(self._receipt_payload(
                    approval_id, request_digest, consumer_id, float(consumed_at), key_id,
                ))
            connection.execute(
                """INSERT INTO consumed_approvals
                   (approval_id, request_digest, consumer_id, consumed_at,
                    receipt_version, receipt_key_id, receipt_mac)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    approval_id, request_digest, consumer_id, float(consumed_at),
                    version, key_id, mac,
                ),
            )
            return {
                "allowed": True,
                "decision": "APPROVAL_CONSUMED",
                "approval_id": approval_id,
                "consumer_id": consumer_id,
                "consumed_at": float(consumed_at),
            }

    @property
    def receipt_authentication_configured(self) -> bool:
        """Expose whether host-provisioned receipt authentication is enabled.

        This reveals no key material and does not assert that any receipt passed
        verification; callers must use verified_lookup for that observation.
        """
        return self._receipt_signing_key is not None

    def lookup(self, approval_id: str) -> dict[str, object] | None:
        """Return the stored receipt fields without authenticating them."""
        if not isinstance(approval_id, str) or not approval_id.strip():
            raise ValueError("approval_id is required")
        with self._connection() as connection:
            row = connection.execute(
                """SELECT approval_id, request_digest, consumer_id, consumed_at
                   FROM consumed_approvals WHERE approval_id = ?""",
                (approval_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "approval_id": row[0], "request_digest": row[1],
            "consumer_id": row[2], "consumed_at": row[3],
        }

    def verify_lookup(
        self, approval_id: str, *, required_policy_version: int | None = None,
    ) -> ReceiptLookupVerification:
        """Return an explicit, immutable outcome from the authoritative read path.

        A missing row is reported only after SQLite integrity_check and the
        lookup both complete. Version-1 receipts are AUTHENTICATED only after
        _decode_row validates their HMAC and exact key ID. Version-0 receipts
        are explicitly UNAUTHENTICATED and are rejected when HMAC mode is on.
        """
        if not isinstance(approval_id, str) or not approval_id.strip():
            raise ValueError("approval_id is required")
        if (required_policy_version is not None and
                (isinstance(required_policy_version, bool)
                 or not isinstance(required_policy_version, int)
                 or required_policy_version < 0)):
            raise ValueError("required_policy_version must be a non-negative integer")
        if required_policy_version is not None:
            policy_version = self._receipt_policy_version
            if policy_version is None:
                return ReceiptLookupVerification(
                    status="POLICY_VERSION_UNAVAILABLE", receipt=None,
                    verification_method="host_policy_version_check",
                    policy_version=None,
                    required_policy_version=required_policy_version,
                )
            if policy_version < required_policy_version:
                return ReceiptLookupVerification(
                    status="STALE_POLICY_SNAPSHOT", receipt=None,
                    verification_method="host_policy_version_check",
                    policy_version=policy_version,
                    required_policy_version=required_policy_version,
                )
            if policy_version > required_policy_version:
                return ReceiptLookupVerification(
                    status="POLICY_VERSION_MISMATCH", receipt=None,
                    verification_method="host_policy_version_check",
                    policy_version=policy_version,
                    required_policy_version=required_policy_version,
                )
        with self._connection() as connection:
            connection.execute("BEGIN")
            integrity = connection.execute("PRAGMA integrity_check").fetchone()
            if integrity is None or integrity[0] != "ok":
                raise sqlite3.DatabaseError("approval guard integrity check failed")
            row = connection.execute(
                """SELECT approval_id, request_digest, consumer_id, consumed_at,
                          receipt_version, receipt_key_id, receipt_mac
                   FROM consumed_approvals WHERE approval_id = ?""",
                (approval_id,),
            ).fetchone()
        if row is None:
            return ReceiptLookupVerification(
                status="NOT_PRESENT", receipt=None,
                verification_method="sqlite_integrity_check_and_authoritative_lookup",
                policy_version=self._receipt_policy_version,
                required_policy_version=required_policy_version,
            )
        try:
            receipt = self._decode_row(row)
        except RevokedReceiptKeyError:
            return ReceiptLookupVerification(
                status="REVOKED_KEY", receipt=None,
                verification_method="host_key_revocation_policy",
                receipt_version=int(row[4]),
                key_id=row[5] if isinstance(row[5], str) else None,
            )
        version = int(row[4])
        return ReceiptLookupVerification(
            status="AUTHENTICATED" if version == 1 else "UNAUTHENTICATED",
            receipt=MappingProxyType(dict(receipt)),
            verification_method="HMAC-SHA256" if version == 1 else "legacy_integrity_only",
            receipt_version=version,
            key_id=row[5] if version == 1 else None,
            policy_version=self._receipt_policy_version,
            required_policy_version=required_policy_version,
        )

    def verified_lookup(self, approval_id: str) -> dict[str, object] | None:
        """Backward-compatible receipt-only view of the explicit verification outcome."""
        outcome = self.verify_lookup(approval_id)
        return dict(outcome.receipt) if outcome.receipt is not None else None
