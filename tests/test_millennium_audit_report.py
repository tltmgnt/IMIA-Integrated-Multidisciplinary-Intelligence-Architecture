import json

from imia.millennium_audit_report import (
    build_millennium_audit_report,
    render_markdown,
    write_reports,
)
from imia.millennium_workspace import new_workspace


def test_empty_directory_reports_all_six_as_uninitialized(tmp_path):
    report = build_millennium_audit_report(tmp_path)
    assert report["summary"]["tracks_total"] == 6
    assert report["summary"]["workspaces_not_initialized"] == 6
    assert report["summary"]["proofs_complete"] == 0
    assert report["summary"]["solutions_claimed"] == 0
    assert all(t["workspace_status"] == "NOT_INITIALIZED" for t in report["tracks"])


def test_initialized_workspace_is_hashed_and_audited(tmp_path):
    workspace = new_workspace("p-vs-np")
    workspace["target_obligation_ids"] = [workspace["obligations"][0]["id"]]
    path = tmp_path / "p-vs-np.json"
    path.write_text(json.dumps(workspace, sort_keys=True), encoding="utf-8")

    report = build_millennium_audit_report(tmp_path)
    track = next(t for t in report["tracks"] if t["problem_id"] == "p-vs-np")
    assert track["workspace_status"] == "AUDITED"
    assert len(track["workspace_sha256"]) == 64
    assert track["obligations_total"] == len(workspace["obligations"])
    assert track["target_roots"] == workspace["target_obligation_ids"]
    assert track["structurally_valid"] is True
    assert track["unresolved_obligations"]
    assert report["governance"]["proof_complete"] is False


def test_missing_target_mapping_remains_explicit_gap(tmp_path):
    workspace = new_workspace("riemann-hypothesis")
    path = tmp_path / "riemann-hypothesis.json"
    path.write_text(json.dumps(workspace), encoding="utf-8")
    report = build_millennium_audit_report(tmp_path)
    track = next(t for t in report["tracks"] if t["problem_id"] == "riemann-hypothesis")
    assert any(e["code"] == "TARGET_CLAIM_UNMAPPED" for e in track["audit_errors"])
    assert track["structurally_valid"] is False


def test_invalid_workspace_is_reported_without_aborting_portfolio(tmp_path):
    (tmp_path / "navier-stokes.json").write_text("{bad json", encoding="utf-8")
    report = build_millennium_audit_report(tmp_path)
    track = next(t for t in report["tracks"] if t["problem_id"] == "navier-stokes")
    assert track["workspace_status"] == "INVALID_WORKSPACE"
    assert report["summary"]["workspaces_invalid"] == 1
    assert len(report["tracks"]) == 6


def test_report_digest_and_markdown_are_deterministic(tmp_path):
    workspace = new_workspace("hodge-conjecture")
    workspace["target_obligation_ids"] = [workspace["obligations"][0]["id"]]
    (tmp_path / "hodge-conjecture.json").write_text(json.dumps(workspace), encoding="utf-8")
    first = build_millennium_audit_report(tmp_path)
    second = build_millennium_audit_report(tmp_path)
    assert first["report_sha256"] == second["report_sha256"]
    assert render_markdown(first) == render_markdown(second)


def test_write_reports_creates_json_and_markdown(tmp_path):
    report = write_reports(
        tmp_path / "workspaces",
        json_out=tmp_path / "out" / "audit.json",
        markdown_out=tmp_path / "out" / "audit.md",
    )
    assert (tmp_path / "out" / "audit.json").is_file()
    assert (tmp_path / "out" / "audit.md").is_file()
    assert report["summary"]["tracks_total"] == 6
