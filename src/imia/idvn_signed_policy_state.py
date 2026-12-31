"""Durable anti-rollback head for W27.3 IDVN signed policy histories.

SQLite serializes local acceptance. A separately retained external pin is
required to detect database rollback or deletion; this module never treats the
database as its own rollback-resistant anchor.
"""
from __future__ import annotations

import hashlib
import os
import sqlite3
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .w27_3_signed_policy_history import verify_signed_policy_history

STORE_SCHEMA = "imia.idvn-signed-policy-head.v1"


class IDVNPolicyStateError(ValueError):
    """Local policy state and independently retained pin are inconsistent."""


def _root_fingerprint(public_key: Any) -> str:
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError as exc:
        raise IDVNPolicyStateError("Ed25519 requires cryptography") from exc
    if not isinstance(public_key, Ed25519PublicKey):
        raise IDVNPolicyStateError("trusted_root_public_key must be Ed25519")
    raw = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return hashlib.sha256(raw).hexdigest()


def _validate_pin(sequence: int, digest: str | None) -> None:
    if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 0:
        raise IDVNPolicyStateError("pinned sequence must be a non-negative integer")
    if sequence == 0:
        if digest is not None:
            raise IDVNPolicyStateError("genesis pin must have a null digest")
        return
    if (not isinstance(digest, str) or len(digest) != 64
            or any(ch not in "0123456789abcdef" for ch in digest)):
        raise IDVNPolicyStateError("non-genesis pin requires lowercase SHA-256 digest")


def _connect(database: str | Path) -> sqlite3.Connection:
    if str(database) == ":memory:":
        raise IDVNPolicyStateError("anti-rollback state requires a filesystem database")
    path = Path(database)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    connection = sqlite3.connect(str(path), timeout=15, isolation_level=None)
    os.chmod(path, 0o600)
    connection.execute("PRAGMA busy_timeout=15000")
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA synchronous=FULL")
    connection.execute(
        """CREATE TABLE IF NOT EXISTS idvn_policy_store_metadata (
            singleton INTEGER PRIMARY KEY CHECK(singleton = 1),
            schema_id TEXT NOT NULL
        )"""
    )
    metadata = connection.execute(
        "SELECT schema_id FROM idvn_policy_store_metadata WHERE singleton = 1"
    ).fetchone()
    if metadata is None:
        connection.execute(
            "INSERT INTO idvn_policy_store_metadata (singleton, schema_id) VALUES (1, ?)",
            (STORE_SCHEMA,),
        )
    elif metadata[0] != STORE_SCHEMA:
        connection.close()
        raise IDVNPolicyStateError("unsupported IDVN policy store schema")
    connection.execute(
        """CREATE TABLE IF NOT EXISTS idvn_policy_heads (
            root_fingerprint TEXT PRIMARY KEY,
            sequence INTEGER NOT NULL CHECK(sequence >= 1),
            snapshot_sha256 TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )"""
    )
    return connection


def read_idvn_policy_head(*, database: str | Path,
                          trusted_root_public_key: Any) -> dict[str, Any]:
    fingerprint = _root_fingerprint(trusted_root_public_key)
    connection = _connect(database)
    try:
        row = connection.execute(
            "SELECT sequence, snapshot_sha256, updated_at FROM idvn_policy_heads "
            "WHERE root_fingerprint = ?", (fingerprint,)
        ).fetchone()
    finally:
        connection.close()
    if row is None:
        return {"sequence": 0, "snapshot_sha256": None, "updated_at": None}
    return {"sequence": row[0], "snapshot_sha256": row[1], "updated_at": row[2]}


def verify_idvn_policy_head_pin(*, database: str | Path,
                                trusted_root_public_key: Any,
                                pinned_sequence: int,
                                pinned_snapshot_sha256: str | None) -> dict[str, Any]:
    _validate_pin(pinned_sequence, pinned_snapshot_sha256)
    local = read_idvn_policy_head(
        database=database, trusted_root_public_key=trusted_root_public_key
    )
    matches = (local["sequence"], local["snapshot_sha256"]) == (
        pinned_sequence, pinned_snapshot_sha256
    )
    return {
        "valid": matches,
        "local_head": local,
        "external_pin": {"sequence": pinned_sequence,
                         "snapshot_sha256": pinned_snapshot_sha256},
        "rollback_or_state_loss_detected": not matches,
        "database_itself_rollback_proof": False,
    }


def accept_idvn_policy_successor(*, database: str | Path,
                                 snapshots: Sequence[Mapping[str, Any]],
                                 trusted_root_public_key: Any,
                                 verification_time: str,
                                 pinned_sequence: int,
                                 pinned_snapshot_sha256: str | None) -> dict[str, Any]:
    """Verify full history and atomically accept exactly one successor to pin.

    The returned next_external_pin must be advanced in a separately protected
    anchor before another policy update is accepted.
    """
    _validate_pin(pinned_sequence, pinned_snapshot_sha256)
    if not isinstance(snapshots, Sequence) or isinstance(snapshots, (str, bytes)):
        raise IDVNPolicyStateError("snapshots must be a sequence")
    if len(snapshots) != pinned_sequence + 1:
        raise IDVNPolicyStateError("full history must end at exactly pinned_sequence + 1")
    fingerprint = _root_fingerprint(trusted_root_public_key)
    connection = _connect(database)
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT sequence, snapshot_sha256 FROM idvn_policy_heads "
            "WHERE root_fingerprint = ?", (fingerprint,)
        ).fetchone()
        local = (0, None) if row is None else (row[0], row[1])
        if local != (pinned_sequence, pinned_snapshot_sha256):
            raise IDVNPolicyStateError(
                "local policy head differs from independently retained external pin"
            )
        verified = verify_signed_policy_history(
            snapshots=snapshots,
            trusted_root_public_key=trusted_root_public_key,
            verification_time=verification_time,
            minimum_sequence=1,
        )
        if verified.get("valid") is not True:
            raise IDVNPolicyStateError(
                "signed policy history invalid: " + "; ".join(verified.get("errors", []))
            )
        if verified.get("latest_sequence") != pinned_sequence + 1:
            raise IDVNPolicyStateError("verified history does not advance exactly one sequence")
        if pinned_sequence and snapshots[-1].get("previous_snapshot_sha256") != pinned_snapshot_sha256:
            raise IDVNPolicyStateError("successor predecessor differs from external pin")
        sequence = verified["latest_sequence"]
        digest = verified["latest_snapshot_sha256"]
        connection.execute(
            """INSERT INTO idvn_policy_heads
               (root_fingerprint, sequence, snapshot_sha256, updated_at)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(root_fingerprint) DO UPDATE SET
                 sequence=excluded.sequence,
                 snapshot_sha256=excluded.snapshot_sha256,
                 updated_at=excluded.updated_at""",
            (fingerprint, sequence, digest, verification_time),
        )
        connection.commit()
        return {
            "accepted": True,
            "status": "POLICY_HEAD_ADVANCED",
            "root_fingerprint": fingerprint,
            "sequence": sequence,
            "snapshot_sha256": digest,
            "next_external_pin": {"sequence": sequence, "snapshot_sha256": digest},
            "local_state_durable": True,
            "external_anchor_update_required": True,
            "database_itself_rollback_proof": False,
            "root_owner_identity_authenticated": False,
            "trusted_timestamp_established": False,
        }
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def reconcile_external_pin(*, database: str | Path, snapshots: Sequence[Mapping[str, Any]],
                           trusted_root_public_key: Any, verification_time: str,
                           pinned_sequence: int,
                           pinned_snapshot_sha256: str | None) -> dict[str, Any]:
    """Report recoverable one-step anchor lag without silently advancing it."""
    _validate_pin(pinned_sequence, pinned_snapshot_sha256)
    if len(snapshots) != pinned_sequence + 1:
        return {"status": "BLOCKED", "errors": ["history is not exactly one step ahead"]}
    verified = verify_signed_policy_history(
        snapshots=snapshots, trusted_root_public_key=trusted_root_public_key,
        verification_time=verification_time, minimum_sequence=1,
    )
    if verified.get("valid") is not True:
        return {"status": "BLOCKED", "errors": list(verified.get("errors", []))}
    head = read_idvn_policy_head(
        database=database, trusted_root_public_key=trusted_root_public_key
    )
    expected_previous = snapshots[-1].get("previous_snapshot_sha256")
    if (head["sequence"], head["snapshot_sha256"]) != (
        pinned_sequence + 1, verified["latest_snapshot_sha256"]
    ) or expected_previous != pinned_snapshot_sha256:
        return {"status": "BLOCKED", "errors": ["local head/history/external pin are not a one-step commit lag"]}
    return {
        "status": "EXTERNAL_PIN_UPDATE_REQUIRED",
        "proposed_external_pin": {
            "sequence": verified["latest_sequence"],
            "snapshot_sha256": verified["latest_snapshot_sha256"],
        },
        "automatic_anchor_mutation": False,
        "human_or_host_reconciliation_required": True,
    }
