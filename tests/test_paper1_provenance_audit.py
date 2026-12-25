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



def test_finite_replay_is_optional_and_not_a_campaign_blocker(tmp_path):
    report = build_six_campaign_audit(tmp_path)
    row = next(item for item in report["dossiers"] if item["problem_id"] == "riemann-hypothesis")
    assert "NO_MATCHING_FINITE_REPLAY" not in row["blockers"]
    assert "FINITE_REPLAY_DISCREPANCY" not in row["blockers"]
    assert row["claim_boundary"]["bounded_runs_are_not_campaign_acceptance_basis"] is True
    assert row["finite_replay"]["campaign_mathematical_verification"] == "NOT_PERFORMED"


def test_campaign_specific_general_argument_and_independent_reproduction_are_audited(tmp_path):
    from imia.paper1_provenance_audit import _audit_mathematical_evidence, _audit_independent_reproduction

    evidence_dir = tmp_path / "research/paper1/evidence"
    evidence_dir.mkdir(parents=True)
    artifact = tmp_path / "proof_argument.md"
    artifact.write_text("A retained general mathematical argument.", encoding="utf-8")
    import hashlib
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    evidence = {
        "schema": "imia.paper1.general-mathematical-evidence.v1",
        "campaign_id": "P1-RH",
        "problem_id": "riemann-hypothesis",
        "target_statement_status": "FROZEN_AND_REVIEWED",
        "target_statement": {"source_snapshot_sha256": "c" * 64, "statement_transcription_path": "statement.md", "second_reviewer": "reviewer-2"},
        "arguments": [{
            "argument_id": "arg-1",
            "argument_type": "GENERAL_THEOREM_ARGUMENT",
            "artifact_path": "proof_argument.md",
            "artifact_sha256": digest,
        }],
        "proof_obligations": [{"obligation_id": "RH-01", "status": "DISCHARGED", "argument_refs": ["arg-1"]}],
    }
    (evidence_dir / "riemann-hypothesis.json").write_text(json.dumps(evidence), encoding="utf-8")
    audited = _audit_mathematical_evidence(tmp_path, "riemann-hypothesis", "P1-RH")
    assert audited["status"] == "ARGUMENTS_SUBMITTED_REQUIRES_REVIEW"
    assert audited["argument_count"] == 1
    assert audited["bounded_run_acceptance"] == "PROHIBITED"

    reproduction_dir = tmp_path / "research/paper1/reproductions"
    reproduction_dir.mkdir(parents=True)
    reproduction_artifact = tmp_path / "reproduction.md"
    reproduction_artifact.write_text("Independent reconstruction.", encoding="utf-8")
    reproduction_digest = hashlib.sha256(reproduction_artifact.read_bytes()).hexdigest()
    reproduction = {
        "schema": "imia.paper1.independent-proof-reproduction.v1",
        "campaign_id": "P1-RH",
        "problem_id": "riemann-hypothesis",
        "reproducer_id": "external-reviewer-1",
        "reproducer_affiliation": "Independent institution",
        "conflict_declaration": "No known conflict declared",
        "independent_implementation_description": "Separately reconstructed proof argument",
        "source_argument_sha256": digest,
        "reproduction_artifact_path": "reproduction.md",
        "reproduction_artifact_sha256": reproduction_digest,
        "comparison_method": "Line-by-line lemma and dependency comparison",
        "same_implementation_as_original": False,
        "same_operator_as_original": False,
        "reconstruction_scope": "FULL_ARGUMENT",
        "review_decision": "PENDING",
    }
    (reproduction_dir / "riemann-hypothesis.json").write_text(json.dumps(reproduction), encoding="utf-8")
    reproduced = _audit_independent_reproduction(tmp_path, "riemann-hypothesis", "P1-RH")
    assert reproduced["record_valid"] is True
    assert reproduced["independence_claim_declared"] is True
    assert reproduced["status"] == "REPRODUCTION_SUBMITTED_REQUIRES_REVIEW"


def test_bounded_run_cannot_be_submitted_as_general_argument(tmp_path):
    from imia.paper1_provenance_audit import _audit_mathematical_evidence

    evidence_dir = tmp_path / "research/paper1/evidence"
    evidence_dir.mkdir(parents=True)
    record = {
        "schema": "imia.paper1.general-mathematical-evidence.v1",
        "campaign_id": "P1-RH",
        "problem_id": "riemann-hypothesis",
        "target_statement_status": "NOT_FROZEN",
        "arguments": [{"argument_type": "BOUNDED_RUN", "artifact_path": "run.json", "artifact_sha256": "b" * 64}],
        "proof_obligations": [],
    }
    (evidence_dir / "riemann-hypothesis.json").write_text(json.dumps(record), encoding="utf-8")
    audited = _audit_mathematical_evidence(tmp_path, "riemann-hypothesis", "P1-RH")
    assert audited["status"] == "INVALID"
    assert audited["bounded_run_acceptance"] == "PROHIBITED"



def test_per_campaign_candidate_record_is_bound_as_hypothesis_not_proof(tmp_path):
    import hashlib

    workspace_dir = tmp_path / "research/millennium"
    workspace_dir.mkdir(parents=True)
    workspace = new_workspace("riemann-hypothesis")
    root_id = "riemann-hypothesis-target-theorem"
    starter_ids = [item["id"] for item in workspace["obligations"]]
    workspace["target_obligation_ids"] = [root_id]
    workspace["obligation_decomposition"] = "INCOMPLETE_STARTER_SCAFFOLD_PLUS_EXPLICIT_TARGET_ROOT"
    workspace["obligations"].append({
        "id": root_id,
        "statement": "Every nontrivial zero of zeta(s) lies on the critical line.",
        "kind": "target_theorem",
        "status": "OPEN",
        "required": True,
        "evidence_ids": [],
        "formal_check_ids": [],
        "depends_on": starter_ids,
        "assumptions": ["Official statement transcription awaits second human review."],
        "notes": "Explicit target root; not a proof.",
    })
    (workspace_dir / "riemann-hypothesis.json").write_text(
        json.dumps(workspace), encoding="utf-8"
    )

    candidate_dir = tmp_path / "research/paper1/candidates"
    candidate_dir.mkdir(parents=True)
    candidate = {
        "schema": "imia.paper1.unrestricted-candidate-argument.v1",
        "campaign_id": "P1-RH",
        "problem_id": "riemann-hypothesis",
        "status": "RESEARCH_HYPOTHESIS_NOT_PROOF",
        "candidate_title": "Full-class positivity criterion",
        "primary_obligation": "RH-03",
        "acceptance_state": {
            "argument_submitted": False,
            "formal_proof_submitted": False,
            "independent_reproduction": "NOT_STARTED",
            "human_review": "NOT_REVIEWED",
            "claim_promotion": "PROHIBITED",
        },
    }
    candidate_path = candidate_dir / "riemann-hypothesis.json"
    candidate_path.write_text(json.dumps(candidate), encoding="utf-8")
    expected_sha = hashlib.sha256(candidate_path.read_bytes()).hexdigest()

    report = build_six_campaign_audit(tmp_path)
    row = next(item for item in report["dossiers"] if item["problem_id"] == "riemann-hypothesis")
    assert row["workspace"]["status"] == "AUDITED"
    assert row["workspace"]["structurally_valid"] is True
    assert row["candidate"]["status"] == "PER_CAMPAIGN_RESEARCH_HYPOTHESIS_LINKED"
    assert row["candidate"]["candidate_count"] == 1
    assert row["candidate"]["candidate_ids"] == ["P1-RH:RH-03"]
    assert row["candidate"]["candidate_records"][0]["argument_submitted"] is False
    assert row["candidate"]["per_campaign_record"]["sha256"] == expected_sha
    assert row["lineage"]["candidate_bound"] is True
    assert "NO_GENERAL_MATHEMATICAL_ARGUMENT_SUBMITTED" in row["blockers"]
    assert row["claim_boundary"]["solution_claim"] is False
