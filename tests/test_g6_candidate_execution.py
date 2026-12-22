import hashlib
import subprocess

import pytest

from imia.g6_candidate_execution import (
    execute_candidate, verify_candidate_record, write_candidate_record,
)
from imia.lean_sublemma_runner import SPEC_SCHEMA


def _spec(tmp_path):
    project = tmp_path / "lean"
    project.mkdir()
    (project / "lakefile.lean").write_text("import Lake\n", encoding="utf-8")
    source = project / "Candidate.lean"
    source.write_text(
        "theorem candidate_identity (n : Nat) : n + 0 = n := by simp\n",
        encoding="utf-8",
    )
    manifest = {
        "schema": SPEC_SCHEMA,
        "specification_id": "spec-001",
        "target_claim_id": "claim-001",
        "theorem_name": "candidate_identity",
        "source_path": "Candidate.lean",
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "proposition": "For every natural n, n + 0 = n.",
        "reviewer": "reviewer-1",
        "reviewed_at": "2026-12-21T12:00:00Z",
        "review_attestation": "I reviewed the declaration and source correspondence.",
    }
    return project, source, manifest


def test_records_candidate_specific_lean_acceptance_without_promotion(tmp_path, monkeypatch):
    project, source, manifest = _spec(tmp_path)

    def fake_run(command, **kwargs):
        return subprocess.CompletedProcess(command, 0, "candidate_identity depends on axioms: [propext]\n", "")

    monkeypatch.setattr("imia.lean_sublemma_runner.subprocess.run", fake_run)
    record = execute_candidate(
        "candidate-001", source, project_dir=project, reviewed_specification=manifest
    )
    checked = verify_candidate_record(record)
    assert checked["matches"] is True
    assert checked["status"] == "LEAN_ACCEPTED"
    assert record["payload"]["candidate_id"] == "candidate-001"
    assert record["payload"]["target_claim_id"] == "claim-001"
    assert record["payload"]["proof_registry_mutated"] is False
    assert record["payload"]["claim_promoted"] is False
    assert record["payload"]["proof_validity"] == "NOT_ASSESSED"
    assert "propext" in record["payload"]["tool_output"]["axiom_report_line"]


def test_failed_candidate_is_preserved_as_failed_evidence(tmp_path, monkeypatch):
    project, source, manifest = _spec(tmp_path)

    def fake_run(command, **kwargs):
        return subprocess.CompletedProcess(command, 1, "", "unsolved goals")

    monkeypatch.setattr("imia.lean_sublemma_runner.subprocess.run", fake_run)
    record = execute_candidate(
        "candidate-002", source, project_dir=project, reviewed_specification=manifest
    )
    assert record["payload"]["status"] == "LEAN_REJECTED"
    assert verify_candidate_record(record)["matches"] is True


def test_tampered_record_is_detected(tmp_path, monkeypatch):
    project, source, manifest = _spec(tmp_path)
    monkeypatch.setattr(
        "imia.lean_sublemma_runner.subprocess.run",
        lambda command, **kwargs: subprocess.CompletedProcess(command, 0, "", ""),
    )
    record = execute_candidate(
        "candidate-003", source, project_dir=project, reviewed_specification=manifest
    )
    record["payload"]["candidate_id"] = "attacker-substitution"
    assert verify_candidate_record(record)["matches"] is False


def test_promotion_claim_is_rejected(tmp_path, monkeypatch):
    project, source, manifest = _spec(tmp_path)
    monkeypatch.setattr(
        "imia.lean_sublemma_runner.subprocess.run",
        lambda command, **kwargs: subprocess.CompletedProcess(command, 0, "", ""),
    )
    record = execute_candidate(
        "candidate-004", source, project_dir=project, reviewed_specification=manifest
    )
    record["payload"]["claim_promoted"] = True
    with pytest.raises(ValueError, match="cannot promote"):
        verify_candidate_record(record)


def test_write_requires_valid_digest(tmp_path):
    record = {"payload": {"schema": "imia.g6.candidate-execution.v1", "status": "LEAN_ACCEPTED",
                          "proof_registry_mutated": False, "claim_promoted": False,
                          "proof_validity": "NOT_ASSESSED"}, "sha256": "0" * 64}
    with pytest.raises(ValueError, match="digest mismatch"):
        write_candidate_record(record, tmp_path / "record.json")
