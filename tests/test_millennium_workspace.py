from imia.millennium import list_problems
from imia.millennium_workspace import (
    add_obligation, attach_evidence, attach_formal_check, dashboard,
    initialize_workspace, load_workspace, new_workspace, save_workspace,
    update_obligation, validate_workspace,
)


def test_six_problem_workspaces_have_non_exhaustive_scaffolds():
    for problem in list_problems():
        workspace = new_workspace(problem.id)
        assert not validate_workspace(workspace)
        assert workspace["obligations"]
        assert workspace["obligation_decomposition"] == "INCOMPLETE_STARTER_SCAFFOLD"
        assert workspace["solution_claim"] is False
        assert dashboard(workspace)["obligations_total"] == len(problem.core_obligations)


def test_obligation_lifecycle_and_audit_links():
    workspace = new_workspace("p-vs-np")
    oid = add_obligation(workspace, "Prove a uniform lower bound for the target model")
    update_obligation(workspace, oid, "IN_PROGRESS", notes="Candidate route requires review")
    attach_evidence(workspace, oid, "evidence:paper-001")
    attach_formal_check(workspace, oid, "lean-check-001", "PASSED")
    report = dashboard(workspace)
    assert report["obligations_by_status"]["IN_PROGRESS"] == 1
    assert report["evidence_links"] == 1
    assert report["formal_checks_by_status"]["PASSED"] == 1
    assert report["solution_claim"] is False
    assert workspace["claim_state"] == "PROPOSED"


def test_workspace_round_trip(tmp_path):
    path = tmp_path / "rh.json"
    workspace = new_workspace("riemann-hypothesis")
    save_workspace(workspace, path)
    loaded = load_workspace(path)
    assert dashboard(loaded) == dashboard(workspace)


def test_initialize_refuses_overwrite(tmp_path):
    path = initialize_workspace("hodge-conjecture", tmp_path)
    assert path.exists()
    try:
        initialize_workspace("hodge-conjecture", tmp_path)
    except FileExistsError:
        pass
    else:
        raise AssertionError("initialization must not overwrite an existing workspace")


def test_invalid_status_and_unknown_obligation_are_rejected():
    workspace = new_workspace("navier-stokes")
    try:
        update_obligation(workspace, "missing", "OPEN")
    except KeyError:
        pass
    else:
        raise AssertionError("unknown obligation must be rejected")
    try:
        update_obligation(workspace, workspace["obligations"][0]["id"], "PROVEN")
    except ValueError:
        pass
    else:
        raise AssertionError("uncontrolled PROVEN state must be rejected")
