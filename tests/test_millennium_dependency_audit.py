from imia.millennium_workspace import new_workspace
from imia.millennium_dependency_audit import (
    audit_all_millennium_workspaces, audit_millennium_workspace, workspace_obligation_manifest,
)

def test_workspace_adapter_requires_explicit_target_mapping():
    w = new_workspace("riemann-hypothesis")
    report = audit_millennium_workspace(w)
    assert any(e["code"] == "TARGET_CLAIM_UNMAPPED" for e in report["errors"])
    assert report["proof_complete"] is False

def test_target_mapping_and_transitive_dependency_closure():
    w = new_workspace("p-vs-np")
    a, b, c = w["obligations"]
    w["target_obligation_ids"] = [a["id"]]
    a["depends_on"] = [b["id"]]
    b["depends_on"] = [c["id"]]
    b["assumptions"] = ["deterministic Turing machine model"]
    report = audit_millennium_workspace(w)
    assert report["reachable_obligations"] == sorted([a["id"], b["id"], c["id"]])
    assert report["declared_assumptions"] == ["deterministic Turing machine model"]
    assert report["proof_complete"] is False and report["claim_promoted"] is False

def test_proposed_discharge_never_maps_to_verified():
    w = new_workspace("hodge-conjecture")
    item = w["obligations"][0]
    w["target_obligation_ids"] = [item["id"]]
    item["status"] = "DISCHARGED_PROPOSED"
    manifest = workspace_obligation_manifest(w)
    assert manifest["obligations"][0]["status"] == "IN_REVIEW"

def test_unknown_target_obligation_rejected():
    w = new_workspace("navier-stokes")
    w["target_obligation_ids"] = ["not-a-real-obligation"]
    try: workspace_obligation_manifest(w)
    except ValueError as exc: assert "unknown target" in str(exc)
    else: raise AssertionError("unknown target roots must fail")

def test_all_six_workspaces_report_missing_or_audit(tmp_path):
    reports = audit_all_millennium_workspaces(tmp_path)
    assert len(reports) == 6
    assert all(r["status"] == "WORKSPACE_NOT_INITIALIZED" for r in reports)
