"""SQLite-backed cross-process recovery lease with fencing tokens."""
from __future__ import annotations

import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path


class RecoveryLeaseError(RuntimeError):
    """Raised when a lease is held, expired, or no longer owned."""


class IRRLRecoveryLease:
    """Serialize recovery workers sharing one SQLite database.

    This is not a distributed lock across independent databases or hosts that
    do not share SQLite locking semantics.
    """

    def __init__(
        self,
        database: str | Path,
        *,
        lease_name: str = "irrl-startup-recovery",
        owner_id: str | None = None,
        ttl_seconds: float = 120.0,
    ) -> None:
        if not lease_name.strip():
            raise ValueError("lease_name must be non-empty")
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        self.database = str(database)
        self.lease_name = lease_name
        self.owner_id = owner_id or str(uuid.uuid4())
        self.ttl_seconds = float(ttl_seconds)
        self.fencing_token: int | None = None
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=30, isolation_level=None)
        db.execute("PRAGMA busy_timeout = 30000")
        return db

    def _initialize(self) -> None:
        with closing(self._connect()) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS irrl_recovery_leases (
                    lease_name TEXT PRIMARY KEY,
                    owner_id TEXT NOT NULL,
                    fencing_token INTEGER NOT NULL CHECK (fencing_token > 0),
                    acquired_at REAL NOT NULL,
                    expires_at REAL NOT NULL
                )
            """)

    def acquire(self) -> int:
        """Acquire an absent/expired lease and return its fencing token."""
        now = time.time()
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                row = db.execute(
                    "SELECT owner_id,fencing_token,expires_at "
                    "FROM irrl_recovery_leases WHERE lease_name=?",
                    (self.lease_name,),
                ).fetchone()
                if row is not None and row[2] > now:
                    raise RecoveryLeaseError(
                        f"recovery lease is held by {row[0]} until {row[2]:.6f}"
                    )
                token = int(row[1]) + 1 if row is not None else 1
                db.execute(
                    """INSERT INTO irrl_recovery_leases
                       (lease_name,owner_id,fencing_token,acquired_at,expires_at)
                       VALUES (?,?,?,?,?)
                       ON CONFLICT(lease_name) DO UPDATE SET
                         owner_id=excluded.owner_id,
                         fencing_token=excluded.fencing_token,
                         acquired_at=excluded.acquired_at,
                         expires_at=excluded.expires_at""",
                    (self.lease_name, self.owner_id, token, now, now + self.ttl_seconds),
                )
                db.execute("COMMIT")
            except Exception:
                db.execute("ROLLBACK")
                raise
        self.fencing_token = token
        return token

    def renew(self) -> float:
        """Extend only this owner's current, unexpired lease."""
        if self.fencing_token is None:
            raise RecoveryLeaseError("lease has not been acquired")
        now = time.time()
        expires = now + self.ttl_seconds
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                cursor = db.execute(
                    """UPDATE irrl_recovery_leases SET expires_at=?
                       WHERE lease_name=? AND owner_id=? AND fencing_token=?
                         AND expires_at>?""",
                    (expires, self.lease_name, self.owner_id, self.fencing_token, now),
                )
                if cursor.rowcount != 1:
                    raise RecoveryLeaseError("lease ownership was lost; refusing renewal")
                db.execute("COMMIT")
            except Exception:
                db.execute("ROLLBACK")
                raise
        return expires

    def assert_current(self) -> None:
        """Fail if this exact owner/token is no longer the current lease."""
        if self.fencing_token is None:
            raise RecoveryLeaseError("lease has not been acquired")
        now = time.time()
        with closing(self._connect()) as db:
            row = db.execute(
                """SELECT 1 FROM irrl_recovery_leases
                   WHERE lease_name=? AND owner_id=? AND fencing_token=? AND expires_at>?""",
                (self.lease_name, self.owner_id, self.fencing_token, now),
            ).fetchone()
        if row is None:
            raise RecoveryLeaseError("lease ownership was lost")

    def release(self) -> bool:
        """Release only this exact owner/token; stale owners cannot release successors."""
        if self.fencing_token is None:
            return False
        with closing(self._connect()) as db:
            cursor = db.execute(
                """UPDATE irrl_recovery_leases SET expires_at=0
                   WHERE lease_name=? AND owner_id=? AND fencing_token=?""",
                (self.lease_name, self.owner_id, self.fencing_token),
            )
        released = cursor.rowcount == 1
        if released:
            self.fencing_token = None
        return released
