"""Operational SQLite backup/restore drill for scientific memory."""
from __future__ import annotations
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any
from imia.research_event_store import ResearchEventStore
from imia.scientific_memory import ScientificMemory

REPORT_SCHEMA = "imia.scientific-memory-recovery-drill.v1"

def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def create_sqlite_backup(source: str | Path, destination: str | Path) -> dict[str, Any]:
    """Create a consistent standalone backup; destination must not exist."""
    src, dst = Path(source), Path(destination)
    if not src.is_file():
        raise FileNotFoundError(f"source database does not exist: {src}")
    if src.resolve() == dst.resolve():
        raise ValueError("backup destination must differ from source database")
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        raise FileExistsError(f"backup destination already exists: {dst}")
    source_db = sqlite3.connect(f"file:{src.resolve()}?mode=ro", uri=True)
    backup_db = sqlite3.connect(dst)
    try:
        source_db.backup(backup_db, pages=256, sleep=0.01)
        check = backup_db.execute("PRAGMA integrity_check").fetchone()[0]
        if check != "ok":
            raise sqlite3.DatabaseError(f"backup integrity_check failed: {check}")
    except Exception:
        backup_db.close()
        source_db.close()
        dst.unlink(missing_ok=True)
        raise
    backup_db.close()
    source_db.close()
    return {"path": str(dst), "size_bytes": dst.stat().st_size,
            "sha256": sha256_file(dst), "sqlite_integrity_check": "ok"}

def _snapshot(database: Path, session_id: str) -> dict[str, Any]:
    store = ResearchEventStore(database)
    if session_id not in store.list_sessions():
        raise ValueError(f"session does not exist in database: {session_id}")
    memory = ScientificMemory(store, session_id)
    verification = memory.verify()
    index = memory.build_index()
    return {
        "verification": verification,
        "records": memory.records(),
        "index": {
            "by_record_type": {k: list(v) for k, v in index.by_record_type.items()},
            "by_evidence_ref": {k: list(v) for k, v in index.by_evidence_ref.items()},
            "by_parent_record_id": {k: list(v) for k, v in index.by_parent_record_id.items()},
            "by_superseded_record_id": {k: list(v) for k, v in index.by_superseded_record_id.items()},
        },
    }

def run_recovery_drill(source_database: str | Path, backup_database: str | Path,
                       restored_database: str | Path, *, session_id: str) -> dict[str, Any]:
    """Backup, restore into a fresh path, and compare verified memory state."""
    source, backup, restored = map(Path, (source_database, backup_database, restored_database))
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id is required")
    if len({p.resolve() for p in (source, backup, restored)}) != 3:
        raise ValueError("source, backup and restore paths must be distinct")
    if backup.exists() or restored.exists():
        raise FileExistsError("backup and restore destinations must both be new paths")
    original = _snapshot(source, session_id)
    backup_info = create_sqlite_backup(source, backup)
    if sha256_file(backup) != backup_info["sha256"]:
        raise ValueError("retained backup digest changed before restore")
    backup_db = sqlite3.connect(f"file:{backup.resolve()}?mode=ro", uri=True)
    restore_db = sqlite3.connect(restored)
    try:
        backup_db.backup(restore_db, pages=256, sleep=0.01)
        check = restore_db.execute("PRAGMA integrity_check").fetchone()[0]
        if check != "ok":
            raise sqlite3.DatabaseError(f"restored database integrity_check failed: {check}")
    except Exception:
        restore_db.close()
        backup_db.close()
        restored.unlink(missing_ok=True)
        raise
    restore_db.close()
    backup_db.close()
    recovered = _snapshot(restored, session_id)
    left, right = original["verification"], recovered["verification"]
    comparisons = {
        "record_order_and_content_match": original["records"] == recovered["records"],
        "event_count_match": left["storage_integrity"]["event_count"] == right["storage_integrity"]["event_count"],
        "event_head_match": left["storage_integrity"]["head_digest"] == right["storage_integrity"]["head_digest"],
        "record_count_match": left["record_count"] == right["record_count"],
        "indexes_match": original["index"] == recovered["index"],
        "source_storage_valid": left["storage_integrity"]["valid"],
        "restored_storage_valid": right["storage_integrity"]["valid"],
    }
    report = {
        "schema": REPORT_SCHEMA, "session_id": session_id,
        "status": "PASS" if all(comparisons.values()) else "FAIL",
        "source": {"path": str(source), "database_sha256": sha256_file(source),
                   "event_count": left["storage_integrity"]["event_count"],
                   "record_count": left["record_count"],
                   "head_digest": left["storage_integrity"]["head_digest"]},
        "backup": backup_info,
        "restored": {"path": str(restored), "database_sha256": sha256_file(restored),
                     "event_count": right["storage_integrity"]["event_count"],
                     "record_count": right["record_count"],
                     "head_digest": right["storage_integrity"]["head_digest"],
                     "sqlite_integrity_check": "ok"},
        "comparisons": comparisons, "scientific_truth_established": False,
        "evidence_authenticity_established": False,
        "independent_replication_established": False,
    }
    if report["status"] != "PASS":
        raise RuntimeError("scientific-memory recovery drill comparison failed: " +
                           json.dumps(report, sort_keys=True))
    return report
