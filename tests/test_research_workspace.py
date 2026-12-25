import json

import pytest

from imia.cli import main
from imia.research_workspace import (
    add_evidence,
    add_project,
    add_question,
    init_workspace,
    load_workspace,
    set_progress,
)


def _workspace(tmp_path):
    path = tmp_path / "research-workspace.json"
    init_workspace(path)
    return path


def test_init_is_versioned_private_and_never_overwrites(tmp_path):
    path = _workspace(tmp_path)
    data = load_workspace(path)
    assert data["schema_version"] == "1.0.0"
    assert data["questions"] == []
    with pytest.raises(FileExistsError):
        init_workspace(path)


def test_question_intake_preserves_scope_assumptions_and_output(tmp_path):
    path = _workspace(tmp_path)
    question = add_question(
        path,
        title="Does the model generalize?",
        question="Under which assumptions does the result extend?",
        domain="mathematics",
        scope="Finite-dimensional real vector spaces",
        desired_output="A proof or counterexample with explicit assumptions",
        assumptions=["Continuity", "Compact domain"],
    )
    stored = load_workspace(path)["questions"][0]
    assert stored == question
    assert stored["status"] == "open"
    assert len(stored["assumptions"]) == 2


def test_question_requires_explicit_nonempty_fields(tmp_path):
    path = _workspace(tmp_path)
    with pytest.raises(ValueError, match="question must be a non-empty string"):
        add_question(
            path, title="Title", question=" ", domain="math", scope="scope",
            desired_output="output",
        )


def test_progress_is_user_declared_and_updates_existing_record(tmp_path):
    path = _workspace(tmp_path)
    first = set_progress(path, "question_formulation", "in_progress", "Read the guide")
    second = set_progress(path, "question_formulation", "completed", "Self-marked complete")
    records = load_workspace(path)["progress"]
    assert len(records) == 1
    assert first["concept_id"] == second["concept_id"] == "question_formulation"
    assert records[0]["status"] == "completed"
    assert "self-reported" in load_workspace(path)["interpretation"]["progress"]


def test_progress_rejects_unknown_concept_and_invalid_state(tmp_path):
    path = _workspace(tmp_path)
    with pytest.raises(KeyError, match="unknown concept"):
        set_progress(path, "not-a-concept", "completed")
    with pytest.raises(ValueError, match="status must be one of"):
        set_progress(path, "question_formulation", "mastered")


def test_project_links_to_catalog_pathway_and_question(tmp_path):
    path = _workspace(tmp_path)
    question = add_question(
        path, title="Question", question="What changes?", domain="engineering",
        scope="Declared system", desired_output="Test report",
    )
    project = add_project(
        path, title="Pilot investigation", pathway_id="empirical_science",
        question_id=question["id"],
    )
    assert project["pathway_title"]
    assert load_workspace(path)["projects"][0]["question_id"] == question["id"]


def test_project_rejects_unknown_pathway_or_question(tmp_path):
    path = _workspace(tmp_path)
    with pytest.raises(KeyError, match="unknown pathway"):
        add_project(path, title="Project", pathway_id="missing")
    with pytest.raises(KeyError, match="unknown question"):
        add_project(path, title="Project", pathway_id="mathematics", question_id="missing")


def test_evidence_reference_is_unassessed_not_verified(tmp_path):
    path = _workspace(tmp_path)
    project = add_project(path, title="Project", pathway_id="mathematics")
    evidence = add_evidence(
        path, project["id"], label="Preprint", uri="https://example.org/paper",
        kind="paper", note="Candidate source; review required",
    )
    stored = load_workspace(path)["projects"][0]["evidence"][0]
    assert stored == evidence
    assert stored["verification_status"] == "unassessed"


def test_evidence_rejects_unknown_project_and_kind(tmp_path):
    path = _workspace(tmp_path)
    with pytest.raises(KeyError, match="unknown project"):
        add_evidence(path, "missing", label="Source", uri="https://example.org")
    project = add_project(path, title="Project", pathway_id="mathematics")
    with pytest.raises(ValueError, match="kind must be one of"):
        add_evidence(path, project["id"], label="Source", uri="https://example.org", kind="approved")


def test_workspace_cli_question_and_progress_commands(tmp_path, monkeypatch, capsys):
    path = tmp_path / "workspace.json"
    monkeypatch.setattr("sys.argv", ["imia", "workspace", "init", str(path)])
    main()
    capsys.readouterr()  # discard the workspace-init JSON before the next command
    monkeypatch.setattr(
        "sys.argv",
        ["imia", "workspace", "question", "add", str(path), "--title", "Q",
         "--question", "Why?", "--domain", "mathematics", "--scope", "Integers",
         "--desired-output", "Proof or counterexample"],
    )
    main()
    question = json.loads(capsys.readouterr().out)
    assert question["title"] == "Q"
    monkeypatch.setattr(
        "sys.argv",
        ["imia", "workspace", "progress", "set", str(path), "question_formulation", "completed"],
    )
    main()
    progress = json.loads(capsys.readouterr().out)
    assert progress["status"] == "completed"
