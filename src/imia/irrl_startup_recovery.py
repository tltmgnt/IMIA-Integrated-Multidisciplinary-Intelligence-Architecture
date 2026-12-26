"""Fail-closed startup recovery for the IRRL registries and evidence outbox.

Recovery validates both durable integrity chains before mutating live registries,
restores the latest registry snapshot, replays pending outbox links, and records
an immutable recovery receipt. It never changes scientific claim status.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from threading import RLock
from typing import Any

from .independent_review_gateway import IndependentReviewGateway
from .registry_snapshot_store import PersistentRegistryAdapter


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


class StartupRecoveryError(RuntimeError):
    """Raised when startup recovery cannot safely reach a consistent state."""

    def __init__(self, message: str, report: dict[str, Any]):
        super().__init__(message)
        self.report = report


class IRRLStartupRecovery:
    """Coordinate snapshot restore and durable outbox replay before serving requests.

    The caller must run this once during process startup, before exposing the
    gateway to concurrent readers/writers. This in-process lock does not replace
    a process-wide deployment lock when multiple application workers share a DB.
    """

    def __init__(
        self,
        snapshot_store: PersistentRegistryAdapter,
        gateway: IndependentReviewGateway,
        report_database: str | Path | None = None,
    ):
        if snapshot_store.proof_registry is not gateway.proof_registry:
            raise ValueError("snapshot store and gateway must share the same ProofRegistry")
        if snapshot_store.evidence_registry is not gateway.evidence_registry:
            raise ValueError("snapshot store and gateway must share the same evidence registry")
        self.snapshot_store = snapshot_store
        self.gateway = gateway
        self.report_database = str(report_database or gateway.database)
        self._lock = RLock()
        self._initialize_reports()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.report_database, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout = 30000")
        return db

    def _initialize_reports(self) -> None:
        with closing(self._connect()) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS irrl_recovery_reports (
                    recovery_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    report_json TEXT NOT NULL,
                    report_digest TEXT NOT NULL UNIQUE
                )
            """)
            db.executescript("""
                CREATE TRIGGER IF NOT EXISTS irrl_recovery_reports_no_update
                BEFORE UPDATE ON irrl_recovery_reports BEGIN
                    SELECT RAISE(ABORT, 'recovery reports are immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS irrl_recovery_reports_no_delete
                BEFORE DELETE ON irrl_recovery_reports BEGIN
                    SELECT RAISE(ABORT, 'recovery reports are immutable');
                END;
            """)

    def _record(self, report: dict[str, Any]) -> dict[str, Any]:
        payload = dict(report)
        payload["report_digest"] = _digest(report)
        with closing(self._connect()) as db, db:
            db.execute(
                """INSERT INTO irrl_recovery_reports
                   (recovery_id,created_at,report_json,report_digest)
                   VALUES (?,?,?,?)""",
                (
                    payload["recovery_id"],
                    payload["created_at"],
                    _canonical(payload),
                    payload["report_digest"],
                ),
            )
        return payload

    def recover(self, *, max_items_per_batch: int = 100) -> dict[str, Any]:
        """Restore the latest verified snapshot and drain pending evidence links.

        An invalid snapshot or gateway event chain fails closed before registry
        restoration. Reconciliation failures remain in the durable outbox and
        produce a FAILED recovery receipt for operator diagnosis and retry.
        """
        if max_items_per_batch < 1:
            raise ValueError("max_items_per_batch must be positive")
        with self._lock:
            report: dict[str, Any] = {
                "recovery_id": f"startup-recovery:{datetime.now(timezone.utc).isoformat()}",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "status": "FAILED",
                "snapshot": None,
                "event_chain": None,
                "outbox": {"processed": 0, "results": []},
                "registry_snapshot_after_replay": None,
                "claim_status_changes": 0,
                "error": None,
            }
            try:
                snapshot_integrity = self.snapshot_store.verify()
                report["snapshot"] = snapshot_integrity
                if not snapshot_integrity.get("valid"):
                    raise RuntimeError(
                        "registry snapshot integrity verification failed: "
                        + str(snapshot_integrity.get("reason", "unknown error"))
                    )
                if snapshot_integrity.get("latest_version", 0) < 1:
                    raise RuntimeError("no persisted registry snapshot; refusing empty-state startup")

                event_integrity = self.gateway.verify_event_chain()
                report["event_chain"] = event_integrity
                if not event_integrity.get("valid"):
                    raise RuntimeError(
                        "IRRL event journal integrity verification failed at sequence "
                        + str(event_integrity.get("sequence", "unknown"))
                    )

                restored = self.snapshot_store.restore()
                report["snapshot"] = {**snapshot_integrity, "restored": restored}

                results: list[dict[str, Any]] = []
                while True:
                    batch = self.gateway.reconcile_evidence_links(
                        max_items=max_items_per_batch
                    )
                    results.extend(batch["results"])
                    if (
                        batch["processed"] < max_items_per_batch
                        or any(item["state"] != "COMPLETE" for item in batch["results"])
                    ):
                        break
                report["outbox"] = {
                    "processed": len(results),
                    "results": results,
                    "pending": sum(item["state"] != "COMPLETE" for item in results),
                }
                if report["outbox"]["pending"]:
                    raise RuntimeError("one or more evidence outbox entries remain pending")

                if results:
                    report["registry_snapshot_after_replay"] = self.snapshot_store.save(
                        expected_version=snapshot_integrity["latest_version"]
                    )
                report["status"] = "RECOVERED"
                report["claim_status_changes"] = 0
                return self._record(report)
            except Exception as exc:
                report["error"] = f"{type(exc).__name__}: {exc}"
                recorded = self._record(report)
                raise StartupRecoveryError(
                    "IRRL startup recovery failed closed; do not expose the gateway",
                    recorded,
                ) from exc

    def get_report(self, recovery_id: str) -> dict[str, Any]:
        """Read and digest-check a previously recorded recovery receipt."""
        with self._connect() as db:
            row = db.execute(
                "SELECT report_json,report_digest FROM irrl_recovery_reports WHERE recovery_id=?",
                (recovery_id,),
            ).fetchone()
        if row is None:
            raise KeyError(recovery_id)
        report = json.loads(row["report_json"])
        declared = report.pop("report_digest", None)
        actual = _digest(report)
        if declared != actual or declared != row["report_digest"]:
            raise StartupRecoveryError(
                "stored recovery report integrity check failed",
                {"recovery_id": recovery_id, "status": "FAILED", "error": "digest mismatch"},
            )
        report["report_digest"] = declared
        return report
