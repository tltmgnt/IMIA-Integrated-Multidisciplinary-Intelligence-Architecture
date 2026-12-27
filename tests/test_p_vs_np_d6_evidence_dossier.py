import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOSSIER = ROOT / "docs" / "research" / "P_VS_NP_D6_EVIDENCE_DOSSIER.json"
DOC = ROOT / "docs" / "research" / "P_VS_NP_D6_EVIDENCE_DOSSIER.md"


def load_dossier():
    return json.loads(DOSSIER.read_text(encoding="utf-8"))


def test_d6_preserves_both_resolution_branches_and_no_solution_claim():
    data = load_dossier()
    assert data["solution_claim"] is False
    assert data["branches"]["positive"] == "ACTIVE_P_EQUALS_NP"
    assert data["branches"]["negative"] == "ACTIVE_P_NOT_EQUAL_NP"
    assert data["branches"]["independent_discovery"] == "ACTIVE"


def test_d6_ledger_covers_established_open_and_invalid_claim_classes():
    data = load_dossier()
    by_id = {item["id"]: item for item in data["claim_ledger"]}
    assert {f"C{i:02d}" for i in range(1, 13)} <= set(by_id)
    assert by_id["C07"]["classification"] == "OPEN_POSITIVE_BRANCH"
    assert by_id["C08"]["classification"] == "OPEN_NEGATIVE_BRANCH"
    assert by_id["C10"]["classification"] == "INVALID_INFERENCE"
    assert by_id["C11"]["classification"] == "INVALID_INFERENCE"
    assert by_id["C12"]["classification"] == "INVALID_INFERENCE"


def test_d6_contains_required_adversarial_patterns():
    data = load_dossier()
    patterns = " ".join(item["pattern"].lower() for item in data["adversarial_cases"])
    for phrase in (
        "bounded sat experiments",
        "unbounded parameter",
        "restricted circuit",
        "p/poly",
        "infinitely many",
        "runtime bound",
        "abstract np-complete",
        "lean kernel",
        "proof barrier",
    ):
        assert phrase in patterns
    assert len(data["adversarial_cases"]) >= 10


def test_d6_does_not_claim_axiom_audit_is_complete():
    audit = load_dossier()["lean_audit"]
    assert audit["required"] is True
    assert audit["completed"] is False
    assert any("#print axioms" in command for command in audit["commands"])


def test_d6_enforces_scope_and_governance_invariants():
    governance = load_dossier()["governance"]
    assert governance["automatic_claim_promotion"] is False
    assert governance["finite_experiments_are_proof"] is False
    assert governance["restricted_lower_bound_is_unrestricted"] is False
    assert governance["nonuniform_circuits_imply_uniform_P"] is False
    assert governance["lean_build_implies_statement_fidelity"] is False
    assert governance["ci_success_implies_mathematical_solution"] is False
    assert governance["failed_and_inconclusive_evidence_retained"] is True


def test_d6_document_states_the_acceptance_boundary_and_next_step():
    doc = DOC.read_text(encoding="utf-8").lower()
    assert "does not decide p versus np" in doc
    assert "all-sufficiently-large-length" in doc
    assert "statement-fidelity" in doc
    assert "d7 route execution" in doc
