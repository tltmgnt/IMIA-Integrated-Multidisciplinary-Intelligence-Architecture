from imia.domain_campaign_models import EXPERIMENT_CLASS, run_all_domain_campaigns, run_domain_campaign
from imia.six_campaign_cycle import run_cycle


def test_all_six_bounded_domain_models_execute_and_validate():
    records = run_all_domain_campaigns()
    assert len(records) == 6
    assert all(record["experiment_class"] == EXPERIMENT_CLASS for record in records)
    assert all(record["execution_status"] == "PASS" for record in records)
    assert all(record["contract_validation"]["valid"] for record in records)
    assert all(record["solution_claim"] is False for record in records)
    assert all(record["theorem_verified"] is False for record in records)
    assert all(record["independent_reproduction_status"] == "NOT_RUN" for record in records)


def test_navier_stokes_uses_three_dimensional_incompressible_fourier_galerkin_model():
    record = run_domain_campaign("navier-stokes")
    assert record["components"]["dimension"] == 3
    assert "Fourier-Galerkin" in record["mathematical_object"]
    assert record["checks"]["incompressibility_residual_small"]


def test_yang_mills_uses_four_dimensional_su2_wilson_lattice():
    record = run_domain_campaign("yang-mills-mass-gap")
    assert record["components"]["gauge_group"] == "SU(2), compact simple"
    assert record["components"]["dimension"] == 4
    assert record["output"]["plaquette_count"] == 96


def test_hodge_uses_exact_rational_cohomology_and_cycle_span():
    record = run_domain_campaign("hodge-conjecture")
    assert record["components"]["coefficient_field"] == "Q"
    assert record["checks"]["exact_arithmetic"]
    assert record["checks"]["cycle_span_contains_target"]


def test_bsd_records_good_prime_local_factors_and_hasse_checks():
    record = run_domain_campaign("birch-swinnerton-dyer")
    assert record["components"]["curve"] == "y^2=x^3-x over Q"
    assert record["checks"]["a_p_within_hasse_bound"]


def test_p_vs_np_runs_bounded_3sat_and_verifies_witnesses():
    record = run_domain_campaign("p-vs-np")
    assert record["checks"]["enumeration_count_exact"]
    assert record["checks"]["all_witnesses_verified"]
    assert record["output"][-1]["assignments_examined"] == 4096


def test_riemann_model_evaluates_zeta_object_and_discloses_truncation():
    record = run_domain_campaign("riemann-hypothesis")
    assert "Riemann zeta" in record["mathematical_object"]
    assert all(row["successive_difference"] >= 0 for row in record["output"])
    assert "No zero is certified" in record["limitations"][1]


def test_six_campaign_cycle_persists_domain_models_separately_from_smoke_probes():
    report = run_cycle()
    assert len(report["campaigns"]) == 6
    assert report["counts"]["smoke_tests"] == 6
    assert report["counts"]["domain_faithful_bounded_experiments"] == 6
    for campaign in report["campaigns"]:
        assert campaign["probe_experiment_class"] == "SMOKE_TEST_ONLY"
        assert campaign["domain_model"]["experiment_class"] == "DOMAIN_FAITHFUL_BOUNDED"
        assert len(campaign["domain_model_digest"]) == 64
        assert campaign["solution_claim"] is False
