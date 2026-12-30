"""Free, host-managed SQLite monotonic anchor adapter.

This adapter uses a second SQLite database, separate from FI-023 local policy
state. SQLite transactions provide atomic compare-and-swap across processes.
Filesystem permissions reduce accidental/local exposure but do not protect
against an administrator or attacker able to restore/replace this database.
It is a self-hosted development adapter, not hardware-backed anti-rollback.
"""
from __future__ import annotations

import os
import re
import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from imia.approval_policy_anchor import ApprovalPolicyAnchorError
from imia.approval_policy_state import _validate_external_pin

_SCHEMA = "imia.fi025-hosted-monotonic-anchor.v1"
_FINGERPRINT = re.compile(r"^[0-9a-f]{64}$")


class SQLiteHostMonotonicAnchor:
    """A free host-managed monotonic anchor stored separately from policy state.

    The database is created with owner-only permissions where supported.
    Every mutation is serialized by BEGIN IMMEDIATE and committed with
    synchronous=FULL. Instantiate a new object after restart to recover state.
    """

    def __init__(self, database: str | os.PathLike[str]) -> None:
        raw_path = Path(database).expanduser()
        raw_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if raw_path.is_symlink():
            raise ApprovalPolicyAnchorError("anchor database path must not be a symlink")
        self.database_path = raw_path.resolve()
        if self.database_path.exists() and not self.database_path.is_file():
            raise ApprovalPolicyAnchorError("anchor database path must be a regular file")
        if not self.database_path.exists():
            try:
                descriptor = os.open(
                    self.database_path,
                    os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                    0o600,
                )
            except FileExistsError:
                # Another process may have created the shared anchor concurrently.
                if self.database_path.is_symlink() or not self.database_path.is_file():
                    raise ApprovalPolicyAnchorError(
                        "anchor database path must be a regular file, not a symlink"
                    ) from None
            else:
                os.close(descriptor)
        try:
            os.chmod(self.database_path, 0o600)
        except OSError:
            # Some platforms do not expose POSIX permission semantics.
            pass
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(
            str(self.database_path), timeout=15, isolation_level=None
        )
        connection.execute("PRAGMA busy_timeout = 15000")
        connection.execute("PRAGMA journal_mode = DELETE")
        connection.execute("PRAGMA synchronous = FULL")
        return connection

    def _initialize(self) -> None:
        connection = self._connect()
        try:
            # Serialize first-use initialization across processes. Without this
            # transaction, two constructors can both observe a missing schema
            # marker and race to insert the same primary key.
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """CREATE TABLE IF NOT EXISTS anchor_metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )"""
            )
            row = connection.execute(
                "SELECT value FROM anchor_metadata WHERE key = 'schema'"
            ).fetchone()
            if row is None:
                connection.execute(
                    "INSERT INTO anchor_metadata(key, value) VALUES ('schema', ?)",
                    (_SCHEMA,),
                )
            elif row[0] != _SCHEMA:
                raise ApprovalPolicyAnchorError(
                    "anchor database schema identifier is incompatible"
                )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS monotonic_heads (
                    root_fingerprint TEXT PRIMARY KEY,
                    sequence INTEGER NOT NULL CHECK(sequence >= 1),
                    snapshot_sha256 TEXT NOT NULL
                )"""
            )
            connection.commit()
        except (sqlite3.Error, ApprovalPolicyAnchorError) as exc:
            connection.rollback()
            if isinstance(exc, ApprovalPolicyAnchorError):
                raise
            raise ApprovalPolicyAnchorError(
                f"cannot initialize host anchor database: {exc}"
            ) from exc
        finally:
            connection.close()

    @staticmethod
    def _validate_root(root_fingerprint: str) -> None:
        if not isinstance(root_fingerprint, str) or not _FINGERPRINT.fullmatch(
            root_fingerprint
        ):
            raise ApprovalPolicyAnchorError(
                "root_fingerprint must be a lowercase SHA-256 hex digest"
            )

    def read_head(self, *, root_fingerprint: str) -> Mapping[str, Any]:
        self._validate_root(root_fingerprint)
        try:
            with self._connect() as connection:
                row = connection.execute(
                    """SELECT sequence, snapshot_sha256 FROM monotonic_heads
                       WHERE root_fingerprint = ?""",
                    (root_fingerprint,),
                ).fetchone()
        except sqlite3.Error as exc:
            raise ApprovalPolicyAnchorError(f"cannot read host anchor: {exc}") from exc
        if row is None:
            return {"sequence": 0, "snapshot_sha256": None}
        try:
            _validate_external_pin(row[0], row[1])
        except (TypeError, ValueError) as exc:
            raise ApprovalPolicyAnchorError(
                f"stored host anchor head is malformed: {exc}"
            ) from exc
        return {"sequence": row[0], "snapshot_sha256": row[1]}

    def compare_and_swap(
        self,
        *,
        root_fingerprint: str,
        expected_sequence: int,
        expected_snapshot_sha256: str | None,
        new_sequence: int,
        new_snapshot_sha256: str,
    ) -> bool:
        self._validate_root(root_fingerprint)
        try:
            _validate_external_pin(expected_sequence, expected_snapshot_sha256)
            _validate_external_pin(new_sequence, new_snapshot_sha256)
        except (TypeError, ValueError) as exc:
            raise ApprovalPolicyAnchorError(f"invalid compare-and-swap head: {exc}") from exc
        if new_sequence != expected_sequence + 1:
            raise ApprovalPolicyAnchorError(
                "anchor sequence must advance by exactly one"
            )
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                """SELECT sequence, snapshot_sha256 FROM monotonic_heads
                   WHERE root_fingerprint = ?""",
                (root_fingerprint,),
            ).fetchone()
            current = (0, None) if row is None else (row[0], row[1])
            if current != (expected_sequence, expected_snapshot_sha256):
                connection.rollback()
                return False
            connection.execute(
                """INSERT INTO monotonic_heads
                   (root_fingerprint, sequence, snapshot_sha256)
                   VALUES (?, ?, ?)
                   ON CONFLICT(root_fingerprint) DO UPDATE SET
                     sequence=excluded.sequence,
                     snapshot_sha256=excluded.snapshot_sha256""",
                (root_fingerprint, new_sequence, new_snapshot_sha256),
            )
            connection.commit()
            return True
        except sqlite3.Error as exc:
            connection.rollback()
            raise ApprovalPolicyAnchorError(
                f"host anchor compare-and-swap failed: {exc}"
            ) from exc
        finally:
            connection.close()
