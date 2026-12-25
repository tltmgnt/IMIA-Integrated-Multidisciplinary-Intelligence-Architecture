import json

from imia.millennium import list_problems
from imia.millennium_workspace import new_workspace
from imia.paper1_provenance_audit import (
    build_six_campaign_audit,
    render_markdown,
    write_audit,
)


def test_audit_always_emits_six_conservative_dossiers(tmp_path):
    report = build_six_campaign_audit(tmp_path)
    assert report["summary"]["campaigns_total"] == 6
    assert report["summary"]["campaigns_blocked"] == 6
    assert report["summary"]["solutions_claimed"] == 0
    assert report["summary"]["proofs_complete"] == 0
    assert {row["problem_id"] for row in report["dossiers"]} == {
        problem.id for problem in list_problems()
    }
    assert all(row["claim_boundary"]["solution_claim"] is False for row in report["dossiers"])


def test_workspace_and_replay_are_bound_to_matching_campaign(tmp_path):
    research = tmp_path / "research/millennium"
    research.mkdir(parents=True)
    workspace = new_workspace("p-vs-np")
    (research / "p-vs-np.json").write_text(json.dumps(workspace), encoding="utf-8")

    ledger_dir = tmp_path / "artifacts/millennium-candidates"
    ledger_dir.mkdir(parents=True)
    ledger = {
        "schema": "imia.millennium.candidates.v1",
        "proof_validity": "NOT_ASSESSED",
        "candidates": [
            {"candidate_id": "candidate-p-vs-np-001", "problem_id": "p-vs-np"},
            {"candidate_id": "candidate-p-vs-np-002", "problem_id": "p-vs-np"},
        ],
    }
    (ledger_dir / "candidates.json").write_text(json.dumps(ledger), encoding="utf-8")

    formal_dir = tmp_path / "artifacts/millennium-formalization"
    formal_dir.mkdir(parents=True)
    (formal_dir / "drafts.json").write_text(json.dumps({
        "schema": "imia.millennium.formalization-drafts.v1",
        "specifications": [{"problem_id": "p-vs-np", "status": "DRAFT"}],
    }), encoding="utf-8")

    replay_dir = tmp_path / "artifacts/millennium-replay"
    replay_dir.mkdir(parents=True)
    replay = {
        "schema": "imia.millennium.replay.v1",
        "proof_validity": "NOT_ASSESSED",
        "results": [{"candidate_id": "candidate-p-vs-np-001", "replay": {"matches": True}}],
        "unchecked_candidate_ids": ["candidate-p-vs-np-002"],
    }
    (replay_dir / "report.json").write_text(json.dumps(replay), encoding="utf-8")

    report = build_six_campaign_audit(tmp_path)
    row = next(item for item in report["dossiers"] if item["problem_id"] == "p-vs-np")
    assert row["workspace"]["status"] == "AUDITED"
    assert row["candidate"]["status"] == "LINKED"
    assert row["pipeline"]["stages"]["formalization_drafts"]["status"] == "PRESENT_AND_LINKED"
    assert row["candidate"]["candidate_count"] == 2
    assert row["finite_replay"]["status"] == "PARTIAL_REPLAY"
    assert row["finite_replay"]["candidate_semantic_correspondence"] == "NOT_ESTABLISHED"
    assert row["lineage"]["workspace_bound"] is True
    assert row["lineage"]["replay_bound"] is True
    assert row["claim_boundary"]["proof_complete"] is False


def test_write_audit_creates_aggregate_and_six_dossier_files(tmp_path):
    out = tmp_path / "audit-output"
    report = write_audit(tmp_path, out)
    assert (out / "audit.json").is_file()
    assert (out / "audit.md").is_file()
    assert len(list((out / "dossiers").glob("*.json"))) == 6
    parsed = json.loads((out / "audit.json").read_text(encoding="utf-8"))
    assert parsed["report_sha256"] == report["report_sha256"]
    assert "Six-Campaign Provenance Audit" in render_markdown(report)


def test_no_workspace_is_fabricated_when_missing(tmp_path):
    report = build_six_campaign_audit(tmp_path)
    row = next(item for item in report["dossiers"] if item["problem_id"] == "riemann-hypothesis")
    assert row["workspace"]["status"] == "NOT_INITIALIZED"
    assert row["workspace"]["artifact"] is None
    assert "WORKSPACE_NOT_INITIALIZED" in row["blockers"]
