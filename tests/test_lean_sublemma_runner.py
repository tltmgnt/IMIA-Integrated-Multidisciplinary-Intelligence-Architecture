import subprocess
import pytest
from imia.lean_sublemma_runner import verify_sublemma

def _project(tmp_path):
    project = tmp_path / "lean"
    project.mkdir()
    (project / "lakefile.lean").write_text("import Lake\\n")
    source = project / "IMIA" / "Candidate.lean"
    source.parent.mkdir()
    source.write_text("import Mathlib\\nnamespace Candidate\\ntheorem trivial_identity (n : Nat) : n + 0 = n := by simp\\nend Candidate\\n")
    return project, source

def _run(project, source, **kwargs):
    return verify_sublemma(source, "Candidate.trivial_identity", project_dir=project,
        approved_specification_id="SPEC-001", human_reviewed=True, **kwargs)

def test_requires_human_review(tmp_path):
    project, source = _project(tmp_path)
    with pytest.raises(ValueError, match="human_reviewed"):
        verify_sublemma(source, "Candidate.trivial_identity", project_dir=project,
            approved_specification_id="SPEC-001", human_reviewed=False)

@pytest.mark.parametrize("bad", ["sorry", "admit", "axiom"])
def test_rejects_proof_escape_tokens(tmp_path, bad):
    project, source = _project(tmp_path)
    source.write_text(f"import Mathlib\\n-- {bad}\\n")
    with pytest.raises(ValueError, match="forbidden proof escape"):
        _run(project, source)

def test_rejects_source_outside_project(tmp_path):
    project, _ = _project(tmp_path)
    outside = tmp_path / "Outside.lean"
    outside.write_text("import Mathlib\\n")
    with pytest.raises(ValueError, match="inside the Lean project"):
        _run(project, outside)

def test_rejects_invalid_theorem_identifier(tmp_path):
    project, source = _project(tmp_path)
    with pytest.raises(ValueError, match="qualified Lean identifier"):
        verify_sublemma(source, "Candidate; IO.println", project_dir=project,
            approved_specification_id="SPEC-001", human_reviewed=True)

def test_records_success_without_claim_promotion(tmp_path, monkeypatch):
    project, source = _project(tmp_path)
    def fake_run(command, **kwargs):
        assert command[:3] == ["lake", "env", "lean"]
        assert kwargs["cwd"] == project.resolve()
        return subprocess.CompletedProcess(command, 0,
            "Candidate.trivial_identity depends on axioms: [propext]\\n", "")
    monkeypatch.setattr(subprocess, "run", fake_run)
    result = _run(project, source)
    assert result["status"] == "LEAN_ACCEPTED"
    assert result["source_sha256"]
    assert result["proof_registry_mutated"] is False
    assert result["claim_promoted"] is False
    assert result["millennium_problem_solved"] is False

def test_records_lean_rejection(tmp_path, monkeypatch):
    project, source = _project(tmp_path)
    def fake_run(command, **kwargs):
        return subprocess.CompletedProcess(command, 1, "", "unsolved goals")
    monkeypatch.setattr(subprocess, "run", fake_run)
    result = _run(project, source)
    assert result["status"] == "LEAN_REJECTED"
    assert result["return_code"] == 1
    assert result["claim_promoted"] is False

def test_rejects_invalid_timeout(tmp_path):
    project, source = _project(tmp_path)
    with pytest.raises(ValueError, match="timeout_seconds"):
        _run(project, source, timeout_seconds=0)
