import sqlite3
import pytest
from imia.research_event_store import ResearchEventStore
from imia.scientific_memory import ScientificMemory, ScientificMemoryRecord
from imia.scientific_memory_recovery import create_sqlite_backup, run_recovery_drill, sha256_file

def _database(path):
    memory = ScientificMemory(ResearchEventStore(path), "drill-session")
    memory.append(ScientificMemoryRecord("h1", "HYPOTHESIS", {"statement": "candidate"}, evidence_refs=("paper:1",)))
    memory.append(ScientificMemoryRecord("e1", "EXPERIMENT", {"protocol": "protocol:1"}, parent_record_ids=("h1",), evidence_refs=("receipt:1",)))
    memory.append(ScientificMemoryRecord("o1", "OUTCOME", {"result": "inconclusive"}, parent_record_ids=("h1", "e1")))
    memory.append(ScientificMemoryRecord("h2", "HYPOTHESIS", {"statement": "revision"}, parent_record_ids=("h1", "o1"), supersedes_record_id="h1"))
    return memory

def test_recovery_drill_restores_verified_history_and_indexes(tmp_path):
    source = tmp_path / "source.sqlite"
    _database(source)
    report = run_recovery_drill(source, tmp_path / "retained.sqlite", tmp_path / "restore.sqlite", session_id="drill-session")
    assert report["status"] == "PASS"
    assert report["source"]["record_count"] == 4
    assert report["backup"]["sha256"] == sha256_file(tmp_path / "retained.sqlite")
    assert all(report["comparisons"].values())
    assert report["scientific_truth_established"] is False

def test_backup_refuses_overwrite_and_uses_sqlite_integrity_check(tmp_path):
    source = tmp_path / "source.sqlite"
    _database(source)
    destination = tmp_path / "backup.sqlite"
    assert create_sqlite_backup(source, destination)["sqlite_integrity_check"] == "ok"
    with pytest.raises(FileExistsError):
        create_sqlite_backup(source, destination)

def test_recovery_drill_requires_distinct_paths_and_new_destinations(tmp_path):
    source = tmp_path / "source.sqlite"
    _database(source)
    with pytest.raises(ValueError, match="distinct"):
        run_recovery_drill(source, source, tmp_path / "restore.sqlite", session_id="drill-session")
    existing = tmp_path / "existing.sqlite"
    sqlite3.connect(existing).close()
    with pytest.raises(FileExistsError):
        run_recovery_drill(source, existing, tmp_path / "restore.sqlite", session_id="drill-session")

def test_recovery_drill_fails_closed_for_missing_session(tmp_path):
    source = tmp_path / "source.sqlite"
    _database(source)
    with pytest.raises(Exception):
        run_recovery_drill(source, tmp_path / "backup.sqlite", tmp_path / "restore.sqlite", session_id="missing")
