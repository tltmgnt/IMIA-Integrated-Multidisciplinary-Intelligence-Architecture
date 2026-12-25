"""W27.15 transactional durable pins for witnessed Merkle tree heads.

SQLite transactions provide atomic local compare-and-swap. The database is not
itself rollback-proof; callers must retain the returned pin in an independently
protected anchor and supply it on every subsequent update.
"""
from __future__ import annotations

import hashlib
import sqlite3
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from imia.w27_12_witnessed_transparency_log import verify_signed_tree_head
from imia.w27_14_pinned_tree_head_extension import verify_pinned_tree_head_extension

STORE_SCHEMA = "imia.w27-15-checkpoint-pin-store.v1"


class CheckpointPinError(ValueError):
    """Raised for malformed, stale, conflicting, or invalid checkpoint pins."""


def _authority_fingerprint(public_key: Ed25519PublicKey) -> str:
    if not isinstance(public_key, Ed25519PublicKey):
        raise CheckpointPinError("authority_public_key must be Ed25519")
    raw = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return hashlib.sha256(raw).hexdigest()


def _digest(value: Any, field: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(char not in "0123456789abcdef" for char in value)
    ):
        raise CheckpointPinError(f"{field} must be a lowercase SHA-256 digest")
    return value


def _size(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise CheckpointPinError(f"{field} must be a positive integer")
    return value


def _connect(database: str | Path) -> sqlite3.Connection:
    if str(database) == ":memory:":
        raise CheckpointPinError("durable checkpoint pins require a filesystem database")
    path = Path(database)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path), timeout=15, isolation_level=None)
    connection.execute("PRAGMA busy_timeout = 15000")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA synchronous = FULL")
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS checkpoint_pins (
            log_id TEXT NOT NULL,
            authority_fingerprint TEXT NOT NULL,
            tree_head_sha256 TEXT NOT NULL,
            tree_size INTEGER NOT NULL CHECK(tree_size >= 1),
            root_sha256 TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (log_id, authority_fingerprint)
        )
        """
    )
    return connection


def read_checkpoint_pin(
    *, database: str | Path, log_id: str, authority_public_key: Ed25519PublicKey,
) -> dict[str, Any] | None:
    """Read the current local pin in one log/authority trust domain."""
    if not isinstance(log_id, str) or not log_id.strip():
        raise CheckpointPinError("log_id must be non-empty")
    fingerprint = _authority_fingerprint(authority_public_key)
    with _connect(database) as connection:
        row = connection.execute(
            """SELECT tree_head_sha256, tree_size, root_sha256, updated_at
               FROM checkpoint_pins WHERE log_id = ? AND authority_fingerprint = ?""",
            (log_id, fingerprint),
        ).fetchone()
    if row is None:
        return None
    return {
        "schema": STORE_SCHEMA,
        "log_id": log_id,
        "authority_fingerprint": fingerprint,
        "tree_head_sha256": row[0],
        "tree_size": row[1],
        "root_sha256": row[2],
        "updated_at": row[3],
    }


def initialize_checkpoint_pin(
    *, database: str | Path, tree_head: Mapping[str, Any],
    authority_public_key: Ed25519PublicKey, expected_log_id: str,
    verification_time: str,
) -> dict[str, Any]:
    """Bootstrap a trust domain from an out-of-band authenticated signed head.

    This is insert-if-absent: it never overwrites an existing pin. The caller is
    responsible for authenticating the initial head through an independent
    channel before using it as the trust anchor.
    """
    if not isinstance(verification_time, str) or not verification_time.strip():
        raise CheckpointPinError("verification_time must be non-empty")
    if not isinstance(tree_head, Mapping) or tree_head.get("log_id") != expected_log_id:
        raise CheckpointPinError("initial tree head belongs to another log")
    checked = verify_signed_tree_head(
        tree_head=tree_head, authority_public_key=authority_public_key,
    )
    if not checked.get("valid"):
        raise CheckpointPinError(
            "initial signed tree-head verification failed: "
            + "; ".join(checked.get("errors", []))
        )
    fingerprint = _authority_fingerprint(authority_public_key)
    connection = _connect(database)
    try:
        connection.execute("BEGIN IMMEDIATE")
        existing = connection.execute(
            """SELECT tree_head_sha256 FROM checkpoint_pins
               WHERE log_id = ? AND authority_fingerprint = ?""",
            (expected_log_id, fingerprint),
        ).fetchone()
        if existing is not None:
            raise CheckpointPinError("checkpoint pin already initialized")
        connection.execute(
            """INSERT INTO checkpoint_pins
               (log_id, authority_fingerprint, tree_head_sha256, tree_size, root_sha256, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                expected_log_id, fingerprint, checked["tree_head_sha256"],
                checked["tree_size"], checked["root_sha256"], verification_time,
            ),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    return read_checkpoint_pin(
        database=database, log_id=expected_log_id,
        authority_public_key=authority_public_key,
    ) or {}


def advance_checkpoint_pin(
    *, database: str | Path, previous_tree_head: Mapping[str, Any],
    new_tree_head: Mapping[str, Any], consistency_proof: Sequence[str],
    authority_public_key: Ed25519PublicKey, expected_log_id: str,
    expected_previous_tree_head_sha256: str,
    minimum_tree_size: int, verification_time: str,
) -> dict[str, Any]:
    """Verify an append-only extension and atomically compare-and-swap its pin.

    The caller's expected previous digest is the independently retained CAS
    value. Concurrent writers using the same old pin cannot both advance it.
    """
    expected_digest = _digest(
        expected_previous_tree_head_sha256, "expected_previous_tree_head_sha256",
    )
    floor = _size(minimum_tree_size, "minimum_tree_size")
    if not isinstance(verification_time, str) or not verification_time.strip():
        raise CheckpointPinError("verification_time must be non-empty")

    # Reject a mismatched log namespace before the local pin lookup. A
    # wrong-log request is a trust-domain validation failure, not a CAS race;
    # checking it first preserves the verifier's specific diagnostic.
    if (
        not isinstance(previous_tree_head, Mapping)
        or not isinstance(new_tree_head, Mapping)
        or previous_tree_head.get("log_id") != expected_log_id
        or new_tree_head.get("log_id") != expected_log_id
    ):
        raise CheckpointPinError("tree-head log_id does not match expected log")

    # Fast-fail stale callers against the durable state before validating the
    # supplied extension. This produces an explicit CAS conflict for replayed
    # or outdated requests. The same comparison is repeated inside BEGIN
    # IMMEDIATE below, so this preflight is diagnostic, not the atomic guard.
    current_pin = read_checkpoint_pin(
        database=database, log_id=expected_log_id,
        authority_public_key=authority_public_key,
    )
    if current_pin is None or current_pin["tree_head_sha256"] != expected_digest:
        raise CheckpointPinError("checkpoint pin compare-and-swap conflict")

    verified = verify_pinned_tree_head_extension(
        previous_tree_head=previous_tree_head,
        new_tree_head=new_tree_head,
        consistency_proof=consistency_proof,
        authority_public_key=authority_public_key,
        pinned_tree_head_sha256=expected_digest,
        minimum_tree_size=floor,
        expected_log_id=expected_log_id,
    )
    if not verified.get("valid"):
        raise CheckpointPinError(
            "tree-head extension verification failed: "
            + "; ".join(verified.get("errors", []))
        )
    new_digest = _digest(
        verified.get("accepted_tree_head_sha256"), "accepted_tree_head_sha256",
    )
    new_size = _size(verified.get("accepted_tree_size"), "accepted_tree_size")
    old_size = _size(verified.get("previous_tree_size"), "previous_tree_size")
    root = _digest(new_tree_head.get("root_sha256"), "new_tree_head.root_sha256")
    fingerprint = _authority_fingerprint(authority_public_key)

    connection = _connect(database)
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            """SELECT tree_head_sha256, tree_size FROM checkpoint_pins
               WHERE log_id = ? AND authority_fingerprint = ?""",
            (expected_log_id, fingerprint),
        ).fetchone()
        if row is None:
            raise CheckpointPinError("checkpoint pin is not initialized")
        if row[0] != expected_digest or row[1] != old_size:
            raise CheckpointPinError("checkpoint pin compare-and-swap conflict")
        if new_size <= row[1]:
            raise CheckpointPinError("checkpoint tree size must strictly increase")
        cursor = connection.execute(
            """UPDATE checkpoint_pins
               SET tree_head_sha256 = ?, tree_size = ?, root_sha256 = ?, updated_at = ?
               WHERE log_id = ? AND authority_fingerprint = ?
                 AND tree_head_sha256 = ? AND tree_size = ?""",
            (
                new_digest, new_size, root, verification_time,
                expected_log_id, fingerprint, expected_digest, old_size,
            ),
        )
        if cursor.rowcount != 1:
            raise CheckpointPinError("checkpoint pin compare-and-swap conflict")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    pin = read_checkpoint_pin(
        database=database, log_id=expected_log_id,
        authority_public_key=authority_public_key,
    )
    return {
        "accepted": True,
        "pin": pin,
        "previous_tree_head_sha256": expected_digest,
        "accepted_tree_head_sha256": new_digest,
        "accepted_tree_size": new_size,
        "local_transaction_committed": True,
        "external_anti_rollback_anchor_update_required": True,
        "trusted_time_established": False,
        "authority_owner_identity_authenticated": False,
        "database_itself_rollback_proof": False,
    }


def verify_checkpoint_pin_matches_external(
    *, database: str | Path, log_id: str,
    authority_public_key: Ed25519PublicKey,
    externally_pinned_tree_head_sha256: str,
    externally_pinned_tree_size: int,
) -> dict[str, Any]:
    """Detect local deletion, replacement, or rollback against an external pin."""
    digest = _digest(externally_pinned_tree_head_sha256, "externally_pinned_tree_head_sha256")
    size = _size(externally_pinned_tree_size, "externally_pinned_tree_size")
    local = read_checkpoint_pin(
        database=database, log_id=log_id, authority_public_key=authority_public_key,
    )
    matches = (
        local is not None
        and local["tree_head_sha256"] == digest
        and local["tree_size"] == size
    )
    return {
        "valid": matches,
        "local_pin": local,
        "external_pin": {"tree_head_sha256": digest, "tree_size": size},
        "rollback_or_state_loss_detected": not matches,
        "database_itself_rollback_proof": False,
    }
