import copy
import json
from pathlib import Path

from scripts.validate_navier_stokes_source_freeze import validate_manifest


MANIFEST = (
    Path(__file__).parents[1]
    / "research"
    / "navier-stokes"
    / "wp00-source-freeze.json"
)


def frozen_manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def test_committed_wp00_manifest_is_structurally_valid():
    assert validate_manifest(frozen_manifest()) == []


def test_freezes_comparator_definition_dependency():
    paths = {item["path"] for item in frozen_manifest()["source_files"]}
    assert "NavierStokes/ComparatorDefinitions.lean" in paths


def test_rejects_malformed_source_commit():
    data = frozen_manifest()
    data["source_commit"] = "not-a-git-sha"
    assert any("source_commit" in error for error in validate_manifest(data))


def test_rejects_missing_frozen_blob():
    data = frozen_manifest()
    data["source_files"] = [
        item for item in data["source_files"]
        if item["path"] != "NavierStokes/ComparatorSolution.lean"
    ]
    assert any("missing required frozen files" in error
               for error in validate_manifest(data))


def test_rejects_claim_that_lean_was_run_without_evidence():
    data = frozen_manifest()
    data["toolchain"]["build_status"] = "PASSED"
    assert any("build_status" in error for error in validate_manifest(data))


def test_rejects_scope_expansion_to_unforced_alternatives():
    data = frozen_manifest()
    data["clay_scope"]["alternatives_in_scope"] = ["A", "B", "C", "D"]
    assert any("scoped to alternatives C and D" in error
               for error in validate_manifest(data))


def test_rejects_tectx_promotion_at_source_freeze_stage():
    data = frozen_manifest()
    data["assurance"]["tect_x_decision"] = "ACCEPT"
    assert any("TECT-X must remain BLOCKED" in error
               for error in validate_manifest(data))


def test_rejects_duplicate_source_paths():
    data = frozen_manifest()
    data["source_files"].append(copy.deepcopy(data["source_files"][0]))
    assert any("duplicate source file path" in error
               for error in validate_manifest(data))
