import json
from pathlib import Path
import pytest
from imia.reproduction_execution import execute, _write
from imia.campaign_evidence_registry import canonical_digest


def test_execution_persists_six_dossiers(tmp_path):
    run, manifest = execute(tmp_path, "test-cycle")
    assert manifest["campaigns_executed"] == 6
    assert manifest["selected_observable_matches"] == 6
    assert manifest["status"] == "COMPLETED"
    assert manifest["theorem_verified"] is False
    assert manifest["independent_operator_verified"] is False
    saved = json.loads((run / "manifest.json").read_text())
    digest = saved.pop("manifest_digest")
    assert canonical_digest(saved) == digest
    assert len(saved["files"]) == 8
    for name in saved["files"]:
        assert (run / name).is_file()
    for path in run.glob("*.json"):
        json.loads(path.read_text())


def test_no_overwrite_and_unique_run(tmp_path):
    run, _ = execute(tmp_path, "same-cycle")
    second, _ = execute(tmp_path, "same-cycle")
    assert run != second
    with pytest.raises(FileExistsError):
        _write(run / "primary.json", {})


def test_invalid_cycle_id(tmp_path):
    with pytest.raises(ValueError):
        execute(tmp_path, " ")
