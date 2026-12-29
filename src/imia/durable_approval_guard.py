"""SQLite-backed one-time approval consumption guard.

The ApprovalRegistry authenticates approval records; this component supplies a
cross-instance, cross-process single-use claim. It deliberately stores no signing
keys or approval reasons. A committed consumption remains terminal after restart.
"""
from __future__ import annotations

import math
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


class DurableApprovalConsumptionGuard:
    """Serialize one-time approval consumption through a shared SQLite database."""

    def __init__(self, database: str | Path, *, timeout: float = 5.0) -> None:
        if not isinstance(database, (str, Path)) or not str(database).strip():
            raise ValueError("database path is required")
        if (isinstance(timeout, bool) or not isinstance(timeout, (int, float))
                or not math.isfinite(timeout) or timeout <= 0):
            raise ValueError("timeout must be a positive finite number")
        self.database = Path(database)
        self.timeout = float(timeout)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            connection.execute("PRAGMA synchronous = FULL")
            connection.execute(
                """CREATE TABLE IF NOT EXISTS consumed_approvals (
                    approval_id TEXT PRIMARY KEY,
                    request_digest TEXT NOT NULL,
                    consumer_id TEXT NOT NULL,
                    consumed_at REAL NOT NULL
                )"""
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

    def consume(
        self,
        approval_id: str,
        *,
        request_digest: str,
        consumer_id: str,
        consumed_at: float,
    ) -> dict[str, object]:
        """Atomically claim an approval ID once across independent instances."""
        if not isinstance(approval_id, str) or not approval_id.strip():
            raise ValueError("approval_id is required")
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
                """SELECT request_digest, consumer_id, consumed_at
                   FROM consumed_approvals WHERE approval_id = ?""",
                (approval_id,),
            ).fetchone()
            if existing is not None:
                same_request = existing[0] == request_digest
                return {
                    "allowed": False,
                    "decision": (
                        "APPROVAL_ALREADY_CONSUMED" if same_request
                        else "APPROVAL_ID_CONFLICT"
                    ),
                    "approval_id": approval_id,
                }
            connection.execute(
                """INSERT INTO consumed_approvals
                   (approval_id, request_digest, consumer_id, consumed_at)
                   VALUES (?, ?, ?, ?)""",
                (approval_id, request_digest, consumer_id, float(consumed_at)),
            )
            return {
                "allowed": True,
                "decision": "APPROVAL_CONSUMED",
                "approval_id": approval_id,
                "consumer_id": consumer_id,
                "consumed_at": float(consumed_at),
            }

    def lookup(self, approval_id: str) -> dict[str, object] | None:
        """Return the durable consumption receipt, if one exists."""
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
            "approval_id": row[0],
            "request_digest": row[1],
            "consumer_id": row[2],
            "consumed_at": row[3],
        }

    def verified_lookup(self, approval_id: str) -> dict[str, object] | None:
        """Read one receipt after SQLite integrity_check in the same read transaction.

        A missing row is authoritative only if integrity_check succeeds and the
        query completes. This does not protect against a malicious storage owner.
        """
        if not isinstance(approval_id, str) or not approval_id.strip():
            raise ValueError("approval_id is required")
        with self._connection() as connection:
            connection.execute("BEGIN")
            integrity = connection.execute("PRAGMA integrity_check").fetchone()
            if integrity is None or integrity[0] != "ok":
                raise sqlite3.DatabaseError("approval guard integrity check failed")
            row = connection.execute(
                """SELECT approval_id, request_digest, consumer_id, consumed_at
                   FROM consumed_approvals WHERE approval_id = ?""",
                (approval_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "approval_id": row[0],
            "request_digest": row[1],
            "consumer_id": row[2],
            "consumed_at": row[3],
        }
