import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "tic_dataset_split.py"
SPEC = importlib.util.spec_from_file_location("tic_dataset_split", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
validate_dataset_split = MODULE.validate_dataset_split
SplitValidationError = MODULE.SplitValidationError


def _manifest():
    return {
        "split_id": "heldout-v1",
        "created_utc": "2026-12-23T12:00:00Z",
        "protocol_version": "tic-dataset-split-v1",
        "assignment_method": "deterministic_grouped_random",
        "randomization_seed": 20261223,
        "source_batches": {"batch-train": "train", "batch-val": "validation", "batch-test": "test"},
        "assignments": [
            {"item_id": "a1", "split": "train", "domain": "biology", "source_batch_id": "batch-train", "leakage_group_id": "family-a"},
            {"item_id": "b1", "split": "validation", "domain": "physics", "source_batch_id": "batch-val", "leakage_group_id": "family-b"},
            {"item_id": "c1", "split": "test", "domain": "biology", "source_batch_id": "batch-test", "leakage_group_id": "family-c"},
        ],
        "leakage_group_policy": "all_items_sharing_a_leakage_group_must_remain_in_one_split",
        "frozen": True,
    }


def _inventory(manifest=None):
    assignments = (manifest or _manifest())["assignments"]
    return [
        {key: assignment[key] for key in ("item_id", "domain", "source_batch_id", "leakage_group_id")}
        for assignment in assignments
    ]


def _write(tmp_path, manifest=None, inventory=None):
    manifest = manifest or _manifest()
    inventory = _inventory(manifest) if inventory is None else inventory
    manifest_path = tmp_path / "split.json"
    inventory_path = tmp_path / "inventory.jsonl"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    inventory_path.write_text("".join(json.dumps(row) + "\n" for row in inventory), encoding="utf-8")
    return manifest_path, inventory_path


def test_split_custody_report_is_provenance_aware(tmp_path):
    paths = _write(tmp_path)
    report = validate_dataset_split(*paths)
    assert report["validation_status"] == "valid"
    assert report["coverage"]["split_counts"] == {"train": 1, "validation": 1, "test": 1}
    assert report["custody"]["declared_source_batch_roles_exclude_pilot"] is True
    assert report["coverage"]["cross_split_leakage_group_count"] == 0
    assert len(report["provenance"]["inventory_jsonl_sha256"]) == 64


def test_rejects_leakage_group_crossing_split_boundaries(tmp_path):
    manifest = _manifest()
    manifest["assignments"][1]["leakage_group_id"] = "family-a"
    paths = _write(tmp_path, manifest)
    with pytest.raises(SplitValidationError, match="leakage groups"):
        validate_dataset_split(*paths)


def test_rejects_source_batch_role_mismatch(tmp_path):
    manifest = _manifest()
    manifest["source_batches"]["batch-test"] = "validation"
    paths = _write(tmp_path, manifest)
    with pytest.raises(SplitValidationError, match="role does not match"):
        validate_dataset_split(*paths)


def test_rejects_pilot_or_unknown_source_batch_role(tmp_path):
    manifest = _manifest()
    manifest["source_batches"]["batch-train"] = "pilot"
    paths = _write(tmp_path, manifest)
    with pytest.raises(SplitValidationError, match="schema validation"):
        validate_dataset_split(*paths)


def test_rejects_unassigned_inventory_item(tmp_path):
    manifest = _manifest()
    inventory = _inventory(manifest) + [
        {"item_id": "orphan", "domain": "chemistry", "source_batch_id": "batch-train", "leakage_group_id": "family-z"}
    ]
    paths = _write(tmp_path, manifest, inventory)
    with pytest.raises(SplitValidationError, match="coverage mismatch"):
        validate_dataset_split(*paths)


def test_rejects_duplicate_assignment(tmp_path):
    manifest = _manifest()
    manifest["assignments"].append(dict(manifest["assignments"][0]))
    # Keep the inventory valid so this test isolates duplicate manifest assignments.
    paths = _write(tmp_path, manifest, _inventory(_manifest()))
    with pytest.raises(SplitValidationError, match="duplicate item assignment"):
        validate_dataset_split(*paths)


def test_rejects_inventory_metadata_drift(tmp_path):
    manifest = _manifest()
    inventory = _inventory(manifest)
    inventory[0]["domain"] = "chemistry"
    paths = _write(tmp_path, manifest, inventory)
    with pytest.raises(SplitValidationError, match="differs between assignment and inventory"):
        validate_dataset_split(*paths)


def test_rejects_duplicate_inventory_item(tmp_path):
    manifest = _manifest()
    inventory = _inventory(manifest)
    inventory.append(dict(inventory[0]))
    paths = _write(tmp_path, manifest, inventory)
    with pytest.raises(SplitValidationError, match="duplicate item_id in inventory"):
        validate_dataset_split(*paths)


def test_split_validator_cli_writes_json(tmp_path):
    manifest_path, inventory_path = _write(tmp_path)
    output = tmp_path / "report.json"
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--split-manifest", str(manifest_path),
         "--inventory", str(inventory_path), "--output", str(output)],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["report_metric"] == "imia_tic_dataset_split_custody_v1"
