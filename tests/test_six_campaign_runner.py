from imia.campaign_evidence_registry import CAMPAIGN_IDS
from imia.six_campaign_runner import (
    SCHEMA,
    build_probe_problem,
    run_six_campaign_cycle,
)


def test_runner_executes_and_replays_all_six_bounded_proxies():
    result = run_six_campaign_cycle("test-cycle-001")
    assert result["schema"] == SCHEMA
    assert result["campaigns_expected"] == 6
    assert result["campaigns_executed"] == 6
    assert result["campaigns_reproduced"] == 6
    assert result["status"] == "EXECUTED_AND_REPLAYED"
    assert [d["campaign_id"] for d in result["dossiers"]] == list(CAMPAIGN_IDS)
    assert all(d["execution_status"] == "EXECUTED" for d in result["dossiers"])
    assert all(d["replay"]["valid"] and d["replay"]["reproduced"] for d in result["dossiers"])


def test_runner_never_claims_scientific_discovery_or_theorem_proof():
    result = run_six_campaign_cycle("test-no-proof")
    assert result["scientific_discovery_claim"] is False
    assert result["solution_claim"] is False
    assert result["theorem_verified"] is False
    assert all(d["theorem_verified"] is False for d in result["dossiers"])


def test_each_campaign_has_an_explicit_proxy_family():
    result = run_six_campaign_cycle("test-proxy-labels")
    assert len({d["probe_family"] for d in result["dossiers"]}) == 6
    assert all("not the mathematical problem" in d["scope"] for d in result["dossiers"])


def test_unknown_campaign_rejected():
    try:
        build_probe_problem("unknown-problem")
    except ValueError as exc:
        assert "unsupported campaign id" in str(exc)
    else:
        raise AssertionError("unknown campaign must be rejected")


def test_empty_cycle_id_rejected():
    try:
        run_six_campaign_cycle(" ")
    except ValueError as exc:
        assert "cycle_id" in str(exc)
    else:
        raise AssertionError("empty cycle ID must be rejected")


def test_invalid_state_budget_rejected():
    try:
        run_six_campaign_cycle("test-budget", max_states=0)
    except ValueError as exc:
        assert "max_states" in str(exc)
    else:
        raise AssertionError("invalid budget must be rejected")
