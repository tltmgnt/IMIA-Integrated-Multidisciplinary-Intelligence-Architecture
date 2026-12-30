"""Durable approval-policy head tracking with an independent anti-rollback pin.

SQLite provides transactional local persistence, not rollback resistance. The
host must retain the returned sequence and digest in an independently protected
anchor and supply that exact pin for every subsequent acceptance.
"""
from __future__ import annotations

import hashlib
import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from imia.approval_policy import (
    ApprovalPolicyError,
    verify_signed_approval_policy_snapshot,
)

STORE_SCHEMA = "imia.fi023-approval-policy-head.v1"


class ApprovalPolicyStateError(ValueError):
    """Approval-policy state is malformed, stale, forked, or inconsistent."""


def _root_fingerprint(public_key: Any) -> str:
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError as exc:
        raise ApprovalPolicyStateError(
            "Ed25519 requires the optional cryptography dependency"
        ) from exc
    if not isinstance(public_key, Ed25519PublicKey):
        raise ApprovalPolicyStateError("trusted_root_public_key must be Ed25519")
    raw = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return hashlib.sha256(raw).hexdigest()


def _connect(database: str | Path) -> sqlite3.Connection:
    if str(database) == ":memory:":
        raise ApprovalPolicyStateError(
            "durable approval-policy state requires a filesystem database"
        )
    path = Path(database)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path), timeout=10, isolation_level=None)
    connection.execute("PRAGMA busy_timeout = 10000")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA synchronous = FULL")
    connection.execute(
        """CREATE TABLE IF NOT EXISTS approval_policy_heads (
            root_fingerprint TEXT PRIMARY KEY,
            sequence INTEGER NOT NULL CHECK(sequence >= 1),
            snapshot_sha256 TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )"""
    )
    return connection


def read_approval_policy_head(
    *, database: str | Path, trusted_root_public_key: Any
) -> dict[str, Any]:
    """Read the locally persisted head for one configured Ed25519 root."""
    fingerprint = _root_fingerprint(trusted_root_public_key)
    with _connect(database) as connection:
        row = connection.execute(
            """SELECT sequence, snapshot_sha256, updated_at
               FROM approval_policy_heads WHERE root_fingerprint = ?""",
            (fingerprint,),
        ).fetchone()
    if row is None:
        return {"sequence": 0, "snapshot_sha256": None, "updated_at": None}
    return {"sequence": row[0], "snapshot_sha256": row[1], "updated_at": row[2]}


def _validate_external_pin(
    pinned_head_sequence: int, pinned_head_sha256: str | None
) -> None:
    if (
        isinstance(pinned_head_sequence, bool)
        or not isinstance(pinned_head_sequence, int)
        or pinned_head_sequence < 0
    ):
        raise ApprovalPolicyStateError(
            "pinned_head_sequence must be a non-negative integer"
        )
    if pinned_head_sequence == 0 and pinned_head_sha256 is not None:
        raise ApprovalPolicyStateError("genesis pin must have a null digest")
    if pinned_head_sequence > 0 and (
        not isinstance(pinned_head_sha256, str)
        or len(pinned_head_sha256) != 64
        or any(ch not in "0123456789abcdef" for ch in pinned_head_sha256)
    ):
        raise ApprovalPolicyStateError(
            "non-genesis pin requires a lowercase SHA-256 digest"
        )


def accept_signed_approval_policy_snapshot(
    *,
    database: str | Path,
    snapshot: Mapping[str, Any],
    trusted_root_public_key: Any,
    verification_time: str,
    pinned_head_sequence: int,
    pinned_head_sha256: str | None,
    _connection: sqlite3.Connection | None = None,
) -> dict[str, Any]:
    """Verify and atomically advance the local head against an external pin.

    For first acceptance use (0, None). Persist the returned next_external_pin
    outside this database before accepting another policy update.
    """
    _validate_external_pin(pinned_head_sequence, pinned_head_sha256)
    fingerprint = _root_fingerprint(trusted_root_public_key)
    owns_connection = _connection is None
    connection = _connect(database) if owns_connection else _connection
    try:
        if owns_connection:
            connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            """SELECT sequence, snapshot_sha256 FROM approval_policy_heads
               WHERE root_fingerprint = ?""",
            (fingerprint,),
        ).fetchone()
        local_head = (0, None) if row is None else (row[0], row[1])
        if local_head != (pinned_head_sequence, pinned_head_sha256):
            raise ApprovalPolicyStateError(
                "local approval-policy state differs from independently pinned head"
            )
        if not isinstance(snapshot, Mapping):
            raise ApprovalPolicyStateError("snapshot must be a mapping")
        if snapshot.get("sequence") != pinned_head_sequence + 1:
            raise ApprovalPolicyStateError(
                "snapshot sequence is not exactly the next pinned sequence"
            )
        try:
            verified = verify_signed_approval_policy_snapshot(
                snapshot=snapshot,
                trusted_root_public_key=trusted_root_public_key,
                verification_time=verification_time,
                minimum_sequence=pinned_head_sequence + 1,
                expected_previous_snapshot_sha256=pinned_head_sha256,
            )
        except ApprovalPolicyError as exc:
            raise ApprovalPolicyStateError(
                f"signed approval-policy verification failed: {exc}"
            ) from exc
        connection.execute(
            """INSERT INTO approval_policy_heads
               (root_fingerprint, sequence, snapshot_sha256, updated_at)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(root_fingerprint) DO UPDATE SET
                 sequence=excluded.sequence,
                 snapshot_sha256=excluded.snapshot_sha256,
                 updated_at=excluded.updated_at""",
            (
                fingerprint,
                verified.sequence,
                verified.snapshot_sha256,
                verification_time,
            ),
        )
        if owns_connection:
            connection.commit()
        next_pin = {
            "sequence": verified.sequence,
            "snapshot_sha256": verified.snapshot_sha256,
        }
        return {
            "accepted": True,
            "root_fingerprint": fingerprint,
            "sequence": verified.sequence,
            "snapshot_sha256": verified.snapshot_sha256,
            "next_external_pin": next_pin,
            "local_state_durable": True,
            "external_anti_rollback_anchor_verified": True,
            "external_anchor_update_required": True,
            "database_itself_rollback_proof": False,
            "trusted_timestamp_established": False,
            "root_owner_identity_authenticated": False,
        }
    except Exception:
        if owns_connection:
            connection.rollback()
        raise
    finally:
        if owns_connection:
            connection.close()


def verify_approval_policy_store_matches_pin(
    *,
    database: str | Path,
    trusted_root_public_key: Any,
    pinned_head_sequence: int,
    pinned_head_sha256: str | None,
) -> dict[str, Any]:
    """Fail closed if local state was deleted, replaced, or rolled back."""
    _validate_external_pin(pinned_head_sequence, pinned_head_sha256)
    local = read_approval_policy_head(
        database=database, trusted_root_public_key=trusted_root_public_key
    )
    matches = (local["sequence"], local["snapshot_sha256"]) == (
        pinned_head_sequence,
        pinned_head_sha256,
    )
    return {
        "valid": matches,
        "local_head": local,
        "external_pin": {
            "sequence": pinned_head_sequence,
            "snapshot_sha256": pinned_head_sha256,
        },
        "rollback_or_state_loss_detected": not matches,
        "database_itself_rollback_proof": False,
    }
