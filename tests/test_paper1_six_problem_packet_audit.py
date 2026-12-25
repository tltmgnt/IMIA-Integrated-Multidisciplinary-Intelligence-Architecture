import importlib.util
import json
from pathlib import Path

_AUDIT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "audit_paper1_six_problem_packets.py"
_SPEC = importlib.util.spec_from_file_location("paper1_packet_audit", _AUDIT_PATH)
assert _SPEC is not None and _SPEC.loader is not None
audit_module = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(audit_module)
audit_six_problem_packets = audit_module.audit_six_problem_packets

IDS = {
    "riemann-hypothesis": "P1-RH", "p-vs-np": "P1-PNP",
    "navier-stokes": "P1-NS", "yang-mills-mass-gap": "P1-YM",
    "birch-swinnerton-dyer": "P1-BSD", "hodge-conjecture": "P1-HODGE",
}

def _write(root, relative, value):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")

def _fixture(root):
    for pid, cid in IDS.items():
        cp = f"research/paper1/candidates/{pid}.json"
        _write(root, cp, {
            "schema": "imia.paper1.unrestricted-candidate-argument.v1",
            "campaign_id": cid, "problem_id": pid,
            "status": "RESEARCH_HYPOTHESIS_NOT_PROOF",
            "research_mode": "UNRESTRICTED_MATHEMATICAL_ARGUMENT",
            "bounded_computation_policy": "NOT_USED_AS_ACCEPTANCE_EVIDENCE",
            "acceptance_state": {"claim_promotion": "PROHIBITED"},
            "known_gap": "Unresolved gap.", "proposed_argument_route": "Candidate route.",
            "disqualifying_shortcuts_or_falsifiers": "Finite checks do not prove the claim.",
        })
        _write(root, f"research/paper1/reproduction-requests/{pid}.json", {
            "schema": "imia.paper1.independent-reproduction-request.v1",
            "campaign_id": cid, "problem_id": pid,
            "status": "AWAITING_INDEPENDENT_REVIEWER",
            "candidate_argument": {"path": cp, "source_argument_sha256": None, "submission_status": "NO_ARGUMENT_SUBMITTED"},
            "reviewer": {"name": None, "affiliation": None, "contact": None,
                "conflict_declaration": None, "independence_verification": "PENDING_EXTERNAL_CONFIRMATION"},
            "review_decision": "PENDING",
            "receipt_policy": "Do not convert this request into an independent reproduction receipt.",
        })
        _write(root, f"research/workspaces/millennium/{pid}.json", {
            "schema_version": "1.0.0", "questions": [{"id": f"q-{pid}"}],
            "projects": [{"id": f"project-{pid}", "question_id": f"q-{pid}"}],
            "interpretation": {"workspace_status": "initialized research scaffold; no proof or independent reproduction implied"},
        })

def test_audits_all_six_linked_campaign_packets(tmp_path):
    _fixture(tmp_path)
    report = audit_six_problem_packets(tmp_path)
    assert report["valid"] is True and report["campaigns_audited"] == 6
    assert report["claim_promotion"] is False
    assert report["mathematical_proof_verified"] is False

def test_rejects_cross_campaign_candidate_link(tmp_path):
    _fixture(tmp_path)
    path = tmp_path / "research/paper1/reproduction-requests/riemann-hypothesis.json"
    request = json.loads(path.read_text())
    request["candidate_argument"]["path"] = "research/paper1/candidates/p-vs-np.json"
    path.write_text(json.dumps(request))
    report = audit_six_problem_packets(tmp_path)
    assert report["valid"] is False
    assert any("wrong candidate" in error for error in report["errors"])

def test_rejects_premature_reviewer_identity_or_claim_promotion(tmp_path):
    _fixture(tmp_path)
    path = tmp_path / "research/paper1/reproduction-requests/hodge-conjecture.json"
    request = json.loads(path.read_text())
    request["reviewer"]["name"] = "Invented Reviewer"
    path.write_text(json.dumps(request))
    path = tmp_path / "research/paper1/candidates/p-vs-np.json"
    candidate = json.loads(path.read_text())
    candidate["acceptance_state"]["claim_promotion"] = "APPROVED"
    path.write_text(json.dumps(candidate))
    report = audit_six_problem_packets(tmp_path)
    assert report["valid"] is False
    assert any("reviewer name" in error for error in report["errors"])
    assert any("claim promotion" in error for error in report["errors"])
