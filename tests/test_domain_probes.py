import pytest

from imia.domain_probes import (
    bsd_finite_elliptic_point_count_probe,
    hodge_simplicial_cochain_probe,
    navier_stokes_burgers_probe,
    p_vs_np_bounded_3sat_probe,
    riemann_finite_dirichlet_probe,
    run_domain_probe,
    run_six_domain_probe_cycle,
    yang_mills_u1_lattice_probe,
)


def test_riemann_probe_returns_finite_complex_values():
    result = riemann_finite_dirichlet_probe(cutoff=50, heights=(14.1,))
    assert result["evaluations"][0]["absolute_value"] >= 0
    assert len(result["evaluations"][0]["partial_sum"]) == 2


def test_burgers_probe_is_finite_and_nearly_mass_conservative():
    result = navier_stokes_burgers_probe(cells=32, steps=10)
    assert result["min_value"] <= result["max_value"]
    assert abs(result["mass_drift"]) < 1e-8


def test_u1_lattice_probe_is_deterministic():
    first = yang_mills_u1_lattice_probe(lattice_size=4, seed=7)
    second = yang_mills_u1_lattice_probe(lattice_size=4, seed=7)
    assert first == second
    assert first["plaquette_count"] == 16


def test_hodge_cochain_chain_condition_and_h1():
    result = hodge_simplicial_cochain_probe()
    assert result["chain_condition"] is True
    assert result["h1_dimension"] == 0


def test_bsd_point_counts_only_good_primes():
    result = bsd_finite_elliptic_point_count_probe(prime_limit=19)
    assert result["prime_data"]
    assert all(item["prime"] > 2 for item in result["prime_data"])


def test_bsd_rejects_singular_curve():
    with pytest.raises(ValueError, match="singular"):
        bsd_finite_elliptic_point_count_probe(a=0, b=0)


def test_sat_exhaustively_checks_all_assignments():
    result = p_vs_np_bounded_3sat_probe(variables=4, clauses=5, seed=3)
    assert result["assignments_examined"] == 16
    assert 0 <= result["satisfying_assignments"] <= 16


def test_dispatch_never_claims_theorem_proof():
    result = run_domain_probe("p-vs-np", {"variables": 4, "clauses": 5})
    assert result["theorem_verified"] is False
    assert result["solution_claim"] is False


def test_unknown_campaign_and_bad_config_rejected():
    with pytest.raises(ValueError, match="unsupported"):
        run_domain_probe("unknown")
    with pytest.raises(ValueError, match="config"):
        run_domain_probe("p-vs-np", [])


def test_six_campaign_cycle_runs_all_domain_engines_without_claims():
    result = run_six_domain_probe_cycle("test-domain-cycle")
    assert result["campaigns_expected"] == 6
    assert result["campaigns_executed"] == 6
    assert len({item["campaign_id"] for item in result["dossiers"]}) == 6
    assert result["cross_campaign_analysis"]["status"] == "NOT_PERFORMED"
    assert result["solution_claim"] is False
    assert result["theorem_verified"] is False


def test_six_campaign_cycle_rejects_empty_id():
    with pytest.raises(ValueError, match="cycle_id"):
        run_six_domain_probe_cycle(" ")
