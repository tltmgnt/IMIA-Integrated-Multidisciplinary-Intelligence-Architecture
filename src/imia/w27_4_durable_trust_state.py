"""Durable W27.3 trust-policy head tracking with an external anti-rollback pin.

SQLite provides transactional local persistence. It is not itself rollback-proof:
the caller must retain the returned head in an independently protected anchor
and supply that anchor on every subsequent acceptance.
"""
from __future__ import annotations

import hashlib
import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from imia.w27_3_signed_policy_history import (
    SignedPolicyError, verify_signed_policy_snapshot,
)

STORE_SCHEMA = "imia.w27-4-trust-head-store.v1"


class TrustStateError(ValueError):
    """Trust state is malformed, stale, forked, or inconsistent with its pin."""


def _root_fingerprint(public_key: Any) -> str:
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError as exc:
        raise TrustStateError("Ed25519 requires the optional cryptography dependency") from exc
    if not isinstance(public_key, Ed25519PublicKey):
        raise TrustStateError("trusted_root_public_key must be Ed25519")
    raw = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return hashlib.sha256(raw).hexdigest()


def _connect(database: str | Path) -> sqlite3.Connection:
    if str(database) == ":memory:":
        raise TrustStateError("durable trust state requires a filesystem database")
    path = Path(database)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path), timeout=10, isolation_level=None)
    connection.execute("PRAGMA busy_timeout = 10000")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA synchronous = FULL")
    connection.execute("""
        CREATE TABLE IF NOT EXISTS trust_heads (
            root_fingerprint TEXT PRIMARY KEY,
            sequence INTEGER NOT NULL CHECK(sequence >= 1),
            snapshot_sha256 TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    return connection


def read_trust_head(*, database: str | Path, trusted_root_public_key: Any) -> dict[str, Any]:
    """Read the locally persisted head for one configured Ed25519 root."""
    fingerprint = _root_fingerprint(trusted_root_public_key)
    with _connect(database) as connection:
        row = connection.execute(
            "SELECT sequence, snapshot_sha256, updated_at FROM trust_heads WHERE root_fingerprint = ?",
            (fingerprint,),
        ).fetchone()
    if row is None:
        return {"sequence": 0, "snapshot_sha256": None, "updated_at": None}
    return {"sequence": row[0], "snapshot_sha256": row[1], "updated_at": row[2]}


def accept_signed_policy_snapshot(
    *, database: str | Path, snapshot: Mapping[str, Any],
    trusted_root_public_key: Any, verification_time: str,
    pinned_head_sequence: int, pinned_head_sha256: str | None,
) -> dict[str, Any]:
    """Verify and transactionally advance the trust head against an external pin.

    For an uninitialized trust domain use pin (0, None). After acceptance, store
    the returned sequence/digest in an independently protected anchor before
    accepting another update. The pin is deliberately caller-managed.
    """
    if isinstance(pinned_head_sequence, bool) or not isinstance(pinned_head_sequence, int) or pinned_head_sequence < 0:
        raise TrustStateError("pinned_head_sequence must be a non-negative integer")
    if pinned_head_sequence == 0 and pinned_head_sha256 is not None:
        raise TrustStateError("genesis pin must have a null digest")
    if pinned_head_sequence > 0 and (
        not isinstance(pinned_head_sha256, str) or len(pinned_head_sha256) != 64
        or any(ch not in "0123456789abcdef" for ch in pinned_head_sha256)
    ):
        raise TrustStateError("non-genesis pin requires a lowercase SHA-256 digest")
    fingerprint = _root_fingerprint(trusted_root_public_key)
    connection = _connect(database)
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT sequence, snapshot_sha256 FROM trust_heads WHERE root_fingerprint = ?",
            (fingerprint,),
        ).fetchone()
        local_sequence, local_digest = (0, None) if row is None else (row[0], row[1])
        if (local_sequence, local_digest) != (pinned_head_sequence, pinned_head_sha256):
            raise TrustStateError("local trust state differs from independently pinned head")
        if not isinstance(snapshot, Mapping):
            raise TrustStateError("snapshot must be a mapping")
        if snapshot.get("sequence") != pinned_head_sequence + 1:
            raise TrustStateError("snapshot sequence is not exactly the next pinned sequence")
        result = verify_signed_policy_snapshot(
            snapshot=snapshot,
            trusted_root_public_key=trusted_root_public_key,
            verification_time=verification_time,
            expected_previous_snapshot_sha256=pinned_head_sha256,
            minimum_sequence=pinned_head_sequence + 1,
        )
        if not result["valid"]:
            raise TrustStateError("signed policy verification failed: " + "; ".join(result["errors"]))
        digest = result["snapshot_sha256"]
        connection.execute(
            """INSERT INTO trust_heads(root_fingerprint, sequence, snapshot_sha256, updated_at)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(root_fingerprint) DO UPDATE SET
                 sequence=excluded.sequence,
                 snapshot_sha256=excluded.snapshot_sha256,
                 updated_at=excluded.updated_at""",
            (fingerprint, result["sequence"], digest, verification_time),
        )
        connection.commit()
        return {
            "accepted": True,
            "already_current": False,
            "root_fingerprint": fingerprint,
            "sequence": result["sequence"],
            "snapshot_sha256": digest,
            "next_external_pin": {
                "sequence": result["sequence"],
                "snapshot_sha256": digest,
            },
            "local_state_durable": True,
            "external_anti_rollback_anchor_verified": True,
            "external_anchor_update_required": True,
            "trusted_timestamp_established": False,
            "root_owner_identity_authenticated": False,
        }
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def verify_trust_store_matches_pin(
    *, database: str | Path, trusted_root_public_key: Any,
    pinned_head_sequence: int, pinned_head_sha256: str | None,
) -> dict[str, Any]:
    """Fail closed if local SQLite state was deleted, replaced, or rolled back."""
    local = read_trust_head(database=database, trusted_root_public_key=trusted_root_public_key)
    matches = (local["sequence"], local["snapshot_sha256"]) == (
        pinned_head_sequence, pinned_head_sha256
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
