import json
from pathlib import Path

from jsonschema import Draft202012Validator

from scripts.validate_navier_stokes_eq01 import validate_eq01


AUDIT = (
    Path(__file__).parents[1]
    / "research"
    / "navier-stokes"
    / "wp01-eq01-derivative-audit.json"
)


def audit():
    return json.loads(AUDIT.read_text(encoding="utf-8"))


def test_eq01_audit_specification_is_structurally_valid():
    assert validate_eq01(audit()) == []


def test_uses_three_dimensional_initial_data_and_four_dimensional_space_time():
    data = audit()
    assert data["spaces"]["initial_velocity"]["domain_dimension"] == 3
    assert data["spaces"]["forcing"]["domain_dimension"] == 4


def test_records_both_directions_of_norm_comparison():
    data = audit()["finite_dimensional_norm_comparison"]
    assert data["operator_to_coordinate"]["constant"] == "1"
    assert data["coordinate_to_operator"]["constant"] == "d^(m/2)"


def test_does_not_claim_decay_constant_uniform_in_derivative_order():
    data = audit()["finite_dimensional_norm_comparison"]["uniform_decay_exponent"]
    assert "No uniformity in m" in data


def test_keeps_closed_half_space_boundary_obligation_open():
    data = audit()["boundary_domain_obligation"]
    assert data["status"] == "OPEN"
    assert "iteratedFDerivWithin" in data["issue"]


def test_rejects_premature_tectx_acceptance():
    data = audit()
    data["assurance"]["tect_x_decision"] = "ACCEPT"
    assert any("tect_x_decision must remain BLOCKED" in e for e in validate_eq01(data))


def test_requires_every_proof_obligation():
    data = audit()
    data["proof_obligations"] = [
        item for item in data["proof_obligations"] if item["id"] != "EQ01-L4"
    ]
    assert any("EQ01-L4" in e for e in validate_eq01(data))


def test_rejects_wrong_product_dimension():
    data = audit()
    data["spaces"]["forcing"]["domain_dimension"] = 3
    assert any("forcing domain dimension must be 4" in e for e in validate_eq01(data))


def test_accepts_partial_lean_source_without_promoting_it_to_verified():
    data = audit()
    assert data["assurance"]["lean_proofs"] == "PARTIAL_SOURCE_ADDED_BUILD_PENDING"
    assert data["assurance"]["eq01_status"] == "PARTIAL_FORMALIZATION_BUILD_PENDING"
    assert data["assurance"]["tect_x_decision"] == "BLOCKED"
    assert data["assurance"]["theorem_acceptance"] == "NOT_ACCEPTED"
    assert validate_eq01(data) == []


def test_rejects_partial_eq01_status_without_matching_l1_evidence():
    data = audit()
    data["proof_obligations"][0]["status"] = "NOT_FORMALIZED"
    assert any(
        "partial EQ-01 status requires EQ01-L1" in error
        for error in validate_eq01(data)
    )


def test_rejects_claiming_formalization_verified_without_build_evidence():
    data = audit()
    data["assurance"]["lean_proofs"] = "VERIFIED"
    assert any("assurance.lean_proofs" in error for error in validate_eq01(data))


def test_build_passed_partial_state_does_not_promote_theorem_acceptance():
    data = audit()
    assert data["assurance"]["lean_proofs"] == "PARTIAL_SOURCE_ADDED_BUILD_PENDING"
    assert data["assurance"]["eq01_status"] == "PARTIAL_FORMALIZATION_BUILD_PENDING"
    assert data["assurance"]["tect_x_decision"] == "BLOCKED"
    assert data["assurance"]["wp01_equivalence"] == "NOT_ESTABLISHED"
    assert data["assurance"]["theorem_acceptance"] == "NOT_ACCEPTED"
    assert validate_eq01(data) == []


def test_l2_derivation_is_recorded_without_claiming_lean_formalization():
    data = audit()
    l2 = next(item for item in data["proof_obligations"] if item["id"] == "EQ01-L2")
    proof = (
        Path(__file__).parents[1]
        / "research"
        / "navier-stokes"
        / "eq01-l2-coordinate-to-operator-proof.md"
    )
    text = proof.read_text(encoding="utf-8")
    assert l2["status"] == "ANALYTIC_DERIVATION_RECORDED"
    assert l2["proof_reference"] == "eq01-l2-coordinate-to-operator-proof.md"
    assert "d^{m/2}" in text
    assert "Cauchy" in text
    assert "not a Lean proof" in text
    assert data["assurance"]["tect_x_decision"] == "BLOCKED"
    assert data["assurance"]["theorem_acceptance"] == "NOT_ACCEPTED"


def test_l3_correspondence_is_specified_but_not_claimed_formalized():
    data = audit()
    l3 = next(item for item in data["proof_obligations"] if item["id"] == "EQ01-L3")
    proof = (
        Path(__file__).parents[1]
        / "research"
        / "navier-stokes"
        / "eq01-l3-multi-index-coordinate-correspondence.md"
    )
    text = proof.read_text(encoding="utf-8")
    assert l3["status"] == "ANALYTIC_BRIDGE_SPECIFIED"
    assert l3["proof_reference"] == "eq01-l3-multi-index-coordinate-correspondence.md"
    assert "surjective, not injective" in text
    assert "mixed-partial symmetry" in text
    assert "NOT RUN" in text
    assert data["assurance"]["tect_x_decision"] == "BLOCKED"
    assert data["assurance"]["theorem_acceptance"] == "NOT_ACCEPTED"


def test_l3_lean_combinatorial_source_is_present_without_overstating_scope():
    source = (
        Path(__file__).parents[1]
        / "formal"
        / "lean"
        / "IMIA"
        / "Research"
        / "NavierStokes"
        / "EQ01"
        / "Combinatorics.lean"
    )
    text = source.read_text(encoding="utf-8")
    data = audit()
    l3 = next(item for item in data["proof_obligations"] if item["id"] == "EQ01-L3")
    assert "def coordinateMultiplicity" in text
    assert "theorem sum_coordinateMultiplicity_eq_order" in text
    assert l3["combinatorial_lean_status"] == "TUPLE_TO_MULTI_INDEX_AND_CONVERSE_BUILD_PENDING"
    assert "theorem exists_tuple_with_coordinateMultiplicity" in text
    assert data["assurance"]["tect_x_decision"] == "BLOCKED"
    assert data["assurance"]["theorem_acceptance"] == "NOT_ACCEPTED"



def test_l3_combinatorial_proof_uses_mathlib_fiber_equivalence():
    source = (
        Path(__file__).parents[1]
        / "formal"
        / "lean"
        / "IMIA"
        / "Research"
        / "NavierStokes"
        / "EQ01"
        / "Combinatorics.lean"
    )
    text = source.read_text(encoding="utf-8")
    assert "Equiv.sigmaFiberEquiv i" in text
    assert "theorem exists_tuple_with_coordinateMultiplicity" in text
    assert "Fintype.equivOfCardEq hcard" in text
    assert "Fintype.card_congr hfiber" in text
    assert "sorry" not in text


def test_zero_job_curriculum_workflow_failure_is_preserved_as_unclassified():
    root = Path(__file__).parents[1]
    event_path = (
        root
        / "research"
        / "navier-stokes"
        / "wp01-eq01-ci-unclassified-events.json"
    )
    schema_path = (
        root
        / "research"
        / "p-vs-np"
        / "eventuality"
        / "EVENT_SCHEMA.json"
    )
    event = json.loads(event_path.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema).iter_errors(event))
    assert errors == []
    assert event["event_id"] == "UNCLASSIFIED"
    assert event["event_scope_id"] == "PR1278-CI-UNKNOWN-001"
    assert event["classification_status"] == "UNCLASSIFIED"
    assert event["investigation_required"] is True
    assert event["verification_status"] == "UNVERIFIED"
    assert event["governance_decision"] == "DEFER"
    assert event["commit_sha"] == "76c117dcf4535c12054247b8f0be80bacd6c7ff3"
    assert any("actions/runs/53139617240/jobs" in ref for ref in event["evidence_refs"])


def test_l3_combinatorics_module_is_included_by_eq01_build_target():
    root = Path(__file__).parents[1]
    aggregate = (
        root / "formal" / "lean" / "IMIA" / "Research" / "NavierStokes" / "EQ01.lean"
    )
    text = aggregate.read_text(encoding="utf-8")
    assert "import IMIA.Research.NavierStokes.EQ01.Combinatorics" in text
