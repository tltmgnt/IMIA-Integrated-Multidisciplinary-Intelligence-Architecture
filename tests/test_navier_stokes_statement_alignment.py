import copy
import json
from pathlib import Path

from scripts.validate_navier_stokes_statement_alignment import validate_alignment


ALIGNMENT = (
    Path(__file__).parents[1]
    / "research"
    / "navier-stokes"
    / "wp01-statement-alignment.json"
)


def alignment():
    return json.loads(ALIGNMENT.read_text(encoding="utf-8"))


def test_wp01_alignment_record_is_structurally_valid():
    assert validate_alignment(alignment()) == []


def test_maps_exact_c_and_d_declarations():
    data = alignment()
    assert data["alternatives"]["C"]["lean_declaration"].endswith("navier_stokes_breakdown_R3")
    assert data["alternatives"]["D"]["lean_declaration"].endswith("navier_stokes_breakdown_periodic")


def test_keeps_periodic_pressure_erratum_in_d_solution_class():
    data = alignment()
    requirements = data["alternatives"]["D"]["solution_requirements"]
    assert "pressure periodicity per Clay errata to (8)" in requirements


def test_does_not_add_whole_space_energy_condition_to_d():
    data = alignment()
    assert data["alternatives"]["D"]["energy_bound_required"] is False


def test_rejects_premature_equivalence_acceptance():
    data = alignment()
    data["status"] = "EQUIVALENT"
    assert any("must remain preliminary" in error for error in validate_alignment(data))


def test_rejects_tectx_acceptance_before_open_obligations_close():
    data = alignment()
    data["assurance"]["tect_x_decision"] = "ACCEPT"
    assert any("TECT-X must remain BLOCKED" in error for error in validate_alignment(data))


def test_requires_unforced_a_and_b_scope_boundary():
    data = alignment()
    data["scope_boundary"]["not_established"] = []
    assert any("C/D scope and A/B non-claims" in error for error in validate_alignment(data))


def test_requires_all_six_semantic_equivalence_obligations():
    data = alignment()
    data["equivalence_obligations"] = [
        item for item in data["equivalence_obligations"] if item["id"] != "EQ-02"
    ]
    assert any("EQ-02" in error for error in validate_alignment(data))
