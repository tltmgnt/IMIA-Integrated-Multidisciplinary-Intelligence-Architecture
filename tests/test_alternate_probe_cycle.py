import pytest
from imia.domain_probes import run_six_domain_probe_cycle
from imia.alternate_probe_cycle import compare_cycle
from imia.independent_probes import compare_dossier


def test_all_six_selected_observables_match():
    cycle = run_six_domain_probe_cycle("alternate-test")
    result = compare_cycle(cycle)
    assert result["checks_executed"] == 6
    assert result["selected_observable_matches"] == 6
    assert result["independent_operator_verified"] is False
    assert result["theorem_verified"] is False
    assert all(c["full_output_match"] is False for c in result["checks"])


def test_mutated_cycle_rejected():
    cycle = run_six_domain_probe_cycle("tampered")
    cycle["dossiers"][0]["result"]["changed"] = True
    with pytest.raises(ValueError, match="digest"):
        compare_cycle(cycle)


def test_changed_observable_detected():
    cycle = run_six_domain_probe_cycle("mismatch")
    dossier = next(d for d in cycle["dossiers"] if d["campaign_id"] == "hodge-conjecture")
    dossier["result"]["h1_dimension"] = 99
    assert compare_dossier(dossier)["status"] == "MISMATCH"


def test_tolerance_bound():
    cycle = run_six_domain_probe_cycle("tolerance")
    with pytest.raises(ValueError, match="tolerances"):
        compare_cycle(cycle, abs_tol=1)


def test_missing_campaign_rejected():
    from imia.campaign_evidence_registry import canonical_digest
    cycle = run_six_domain_probe_cycle("missing")
    cycle["dossiers"].pop()
    cycle["cycle_digest"] = canonical_digest({k:v for k,v in cycle.items() if k != "cycle_digest"})
    with pytest.raises(ValueError, match="six"):
        compare_cycle(cycle)
