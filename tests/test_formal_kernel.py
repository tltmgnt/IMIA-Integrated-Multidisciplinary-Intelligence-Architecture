import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from imia.formal_kernel import (
    detect_toolchains, reverify_lean_artifact, verify_lean_artifact,
    verify_record_integrity,
)
from imia.proof_registry import Claim, ProofRegistry


LEAN_OK = "theorem demo : 1 + 1 = 2 := by decide\n"


def _fake_which(command):
    return "/usr/bin/lean" if command == "lean" else None


def _fake_run(args, **kwargs):
    if args[-1] == "--version":
        return subprocess.CompletedProcess(args, 0, "Lean (version 4.15.0)\n", "")
    return subprocess.CompletedProcess(args, 0, "", "")


def test_detects_toolchains_without_claiming_uninstalled_tools():
    with patch("imia.formal_kernel.shutil.which", side_effect=_fake_which), patch(
        "imia.formal_kernel.subprocess.run", side_effect=_fake_run
    ):
        found = detect_toolchains()
    assert found["lean"]["available"] is True
    assert found["coq"]["available"] is False
    assert found["z3"]["available"] is False


def test_executes_lean_and_records_fingerprints(tmp_path):
    source = tmp_path / "Demo.lean"
    dependency = tmp_path / "Dependency.txt"
    source.write_text(LEAN_OK)
    dependency.write_text("fixed dependency")
    with patch("imia.formal_kernel.shutil.which", side_effect=_fake_which), patch(
        "imia.formal_kernel.subprocess.run", side_effect=_fake_run
    ):
        record = verify_lean_artifact(
            source, theorem_name="demo", claim_id="claim-1",
            dependency_paths=[dependency], repository_commit="abc123",
        )
    assert record["execution"]["formal_check_status"] == "FORMAL_CHECK_PASSED"
    assert record["execution"]["exit_code"] == 0
    assert record["dependencies"][0]["sha256"]
    assert verify_record_integrity(record)["valid"]


@pytest.mark.parametrize("source_text", [
    "theorem demo : True := by sorry\n",
    "theorem demo : True := by admit\n",
    "theorem demo : True := by admitted\n",
])
def test_rejects_unresolved_proof_placeholders(tmp_path, source_text):
    source = tmp_path / "Bad.lean"
    source.write_text(source_text)
    with pytest.raises(ValueError, match="placeholder"):
        verify_lean_artifact(source, theorem_name="demo", claim_id="claim-1")


def test_requires_named_theorem(tmp_path):
    source = tmp_path / "Other.lean"
    source.write_text("theorem other : True := by trivial\n")
    with pytest.raises(ValueError, match="declaration"):
        verify_lean_artifact(source, theorem_name="demo", claim_id="claim-1")


def test_compiler_failure_is_preserved_not_promoted(tmp_path):
    source = tmp_path / "Bad.lean"
    source.write_text(LEAN_OK)
    def failed(args, **kwargs):
        if args[-1] == "--version":
            return subprocess.CompletedProcess(args, 0, "Lean 4.15.0", "")
        return subprocess.CompletedProcess(args, 1, "", "type mismatch")
    with patch("imia.formal_kernel.shutil.which", side_effect=_fake_which), patch(
        "imia.formal_kernel.subprocess.run", side_effect=failed
    ):
        result = verify_lean_artifact(source, theorem_name="demo", claim_id="claim-1")
    assert result["execution"]["formal_check_status"] == "FORMAL_CHECK_FAILED"
    assert result["execution"]["exit_code"] == 1
    assert result["assurance_boundary"]["mathematical_claim_accepted"] is False


def test_registry_attachment_preserves_claim_state(tmp_path):
    source = tmp_path / "Demo.lean"
    source.write_text(LEAN_OK)
    registry = ProofRegistry(claims=[Claim("claim-1", "1 + 1 = 2", "PROPOSED")])
    with patch("imia.formal_kernel.shutil.which", side_effect=_fake_which), patch(
        "imia.formal_kernel.subprocess.run", side_effect=_fake_run
    ):
        result = verify_lean_artifact(
            source, theorem_name="demo", claim_id="claim-1",
            registry=registry, evidence_id="lean-demo-001",
        )
    assert result["registry_result"] == "ATTACHED"
    assert result["updated_registry"]["claims"][0]["status"] == "PROPOSED"
    assert result["updated_registry"]["formal_checks"][0]["formal_check_status"] == "FORMAL_CHECK_PASSED"


def test_integrity_detects_dependency_change(tmp_path):
    source = tmp_path / "Demo.lean"
    dependency = tmp_path / "Dep.txt"
    source.write_text(LEAN_OK)
    dependency.write_text("before")
    with patch("imia.formal_kernel.shutil.which", side_effect=_fake_which), patch(
        "imia.formal_kernel.subprocess.run", side_effect=_fake_run
    ):
        record = verify_lean_artifact(
            source, theorem_name="demo", claim_id="claim-1",
            dependency_paths=[dependency],
        )
    dependency.write_text("after")
    check = verify_record_integrity(record)
    assert check["valid"] is False
    assert any("dependency fingerprint changed" in error for error in check["errors"])


def test_integrity_detects_record_tampering(tmp_path):
    source = tmp_path / "Demo.lean"
    source.write_text(LEAN_OK)
    with patch("imia.formal_kernel.shutil.which", side_effect=_fake_which), patch(
        "imia.formal_kernel.subprocess.run", side_effect=_fake_run
    ):
        record = verify_lean_artifact(source, theorem_name="demo", claim_id="claim-1")
    record["execution"]["exit_code"] = 99
    assert verify_record_integrity(record)["valid"] is False


def test_reverification_runs_compiler_again(tmp_path):
    source = tmp_path / "Demo.lean"
    source.write_text(LEAN_OK)
    with patch("imia.formal_kernel.shutil.which", side_effect=_fake_which), patch(
        "imia.formal_kernel.subprocess.run", side_effect=_fake_run
    ):
        record = verify_lean_artifact(source, theorem_name="demo", claim_id="claim-1")
        result = reverify_lean_artifact(record)
    assert result["reproduced"] is True


def test_missing_toolchain_fails_closed(tmp_path):
    source = tmp_path / "Demo.lean"
    source.write_text(LEAN_OK)
    with patch("imia.formal_kernel.shutil.which", return_value=None):
        result = verify_lean_artifact(source, theorem_name="demo", claim_id="claim-1")
    assert result["execution"]["formal_check_status"] == "FORMAL_CHECK_NOT_RUN"
    assert result["execution"]["exit_code"] is None
