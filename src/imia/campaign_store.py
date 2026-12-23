"""Versioned SQLite persistence for IMIA research campaign snapshots.

Snapshots are integrity-checked with SHA-256 and updated using optimistic
version checks. This detects accidental corruption; it is not tamper-proof
storage or a substitute for authenticated, externally protected backups.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any


SCHEMA_VERSION = 1


@dataclass(frozen=True)
class CampaignSnapshot:
    campaign_id: str
    version: int
    payload: dict[str, Any]
    digest: str
    created_at: str


class CampaignVersionConflict(RuntimeError):
    """Raised when a caller attempts to overwrite an unexpected version."""


class CampaignIntegrityError(RuntimeError):
    """Raised when a stored snapshot does not match its recorded digest."""


class CampaignStore:
    """Append-only campaign snapshot history backed by a local SQLite database."""

    def __init__(self, database: str | Path):
        requested = str(database)
        self._uri = requested == ":memory:"
        self.database = (
            f"file:imia_campaign_store_{uuid.uuid4().hex}?mode=memory&cache=shared"
            if self._uri else requested
        )
        if not self._uri:
            Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._anchor = self._connect() if self._uri else None
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database, timeout=10.0, uri=self._uri)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def _connection(self):
        """Commit/rollback a short-lived connection and always close it."""
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def close(self) -> None:
        """Close the anchor connection that keeps a shared in-memory DB alive."""
        if self._anchor is not None:
            self._anchor.close()
            self._anchor = None

    def __enter__(self) -> "CampaignStore":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS campaign_snapshots (
                    campaign_id TEXT NOT NULL,
                    version INTEGER NOT NULL CHECK (version >= 1),
                    payload_json TEXT NOT NULL,
                    digest TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (campaign_id, version)
                )
            """)
            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_campaign_snapshot_latest
                ON campaign_snapshots (campaign_id, version DESC)
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS campaign_store_metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            connection.execute(
                "INSERT OR IGNORE INTO campaign_store_metadata(key, value) VALUES (?, ?)",
                ("schema_version", str(SCHEMA_VERSION)),
            )
            row = connection.execute(
                "SELECT value FROM campaign_store_metadata WHERE key = ?",
                ("schema_version",),
            ).fetchone()
            if row is None or int(row["value"]) != SCHEMA_VERSION:
                raise ValueError("unsupported campaign store schema version")

    @staticmethod
    def _payload(value: Any) -> tuple[str, dict[str, Any], str]:
        raw = value.to_dict() if hasattr(value, "to_dict") else value
        if not isinstance(raw, dict):
            raise ValueError("campaign snapshot must be a dictionary or expose to_dict()")
        campaign_id = raw.get("campaign_id")
        if not isinstance(campaign_id, str) or not campaign_id.strip():
            raise ValueError("campaign snapshot must contain a non-empty campaign_id")
        try:
            encoded = json.dumps(raw, sort_keys=True, separators=(",", ":"),
                                 ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"campaign snapshot must be finite JSON data: {exc}") from exc
        return campaign_id, raw, encoded

    def save(self, campaign: Any, *, expected_version: int | None = None) -> CampaignSnapshot:
        """Append a snapshot; expected_version=0 means create-only."""
        if expected_version is not None and (
            type(expected_version) is not int or expected_version < 0
        ):
            raise ValueError("expected_version must be a non-negative integer or None")
        campaign_id, payload, encoded = self._payload(campaign)
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        created_at = datetime.now(timezone.utc).isoformat()
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT MAX(version) AS version FROM campaign_snapshots WHERE campaign_id = ?",
                (campaign_id,),
            ).fetchone()
            current = row["version"] or 0
            if expected_version is not None and expected_version != current:
                raise CampaignVersionConflict(
                    f"expected version {expected_version}, current version is {current}"
                )
            version = current + 1
            connection.execute(
                """INSERT INTO campaign_snapshots
                   (campaign_id, version, payload_json, digest, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (campaign_id, version, encoded, digest, created_at),
            )
        return CampaignSnapshot(campaign_id, version, payload, digest, created_at)

    def load(self, campaign_id: str, *, version: int | None = None) -> CampaignSnapshot:
        if not isinstance(campaign_id, str) or not campaign_id.strip():
            raise ValueError("campaign_id must be non-empty")
        with self._connect() as connection:
            if version is None:
                row = connection.execute(
                    """SELECT * FROM campaign_snapshots WHERE campaign_id = ?
                       ORDER BY version DESC LIMIT 1""", (campaign_id,)
                ).fetchone()
            else:
                if type(version) is not int or version < 1:
                    raise ValueError("version must be a positive integer")
                row = connection.execute(
                    """SELECT * FROM campaign_snapshots
                       WHERE campaign_id = ? AND version = ?""",
                    (campaign_id, version),
                ).fetchone()
        if row is None:
            raise KeyError(f"campaign snapshot not found: {campaign_id}")
        encoded = row["payload_json"]
        actual_digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        if not hmac.compare_digest(actual_digest, row["digest"]):
            raise CampaignIntegrityError(
                f"snapshot digest mismatch for {campaign_id} version {row['version']}"
            )
        payload = json.loads(encoded)
        if payload.get("campaign_id") != campaign_id:
            raise CampaignIntegrityError("snapshot campaign ID does not match its index")
        return CampaignSnapshot(campaign_id, row["version"], payload,
                                row["digest"], row["created_at"])

    def history(self, campaign_id: str) -> tuple[CampaignSnapshot, ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT version FROM campaign_snapshots WHERE campaign_id = ?
                   ORDER BY version ASC""", (campaign_id,)
            ).fetchall()
        return tuple(self.load(campaign_id, version=row["version"]) for row in rows)

    def list_campaigns(self) -> tuple[dict[str, Any], ...]:
        with self._connect() as connection:
            rows = connection.execute("""
                SELECT campaign_id, MAX(version) AS latest_version,
                       MAX(created_at) AS latest_saved_at
                FROM campaign_snapshots GROUP BY campaign_id
                ORDER BY campaign_id
            """).fetchall()
        return tuple(dict(row) for row in rows)
