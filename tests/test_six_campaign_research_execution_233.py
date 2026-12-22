from dataclasses import replace
import pytest
from imia.six_campaign_research_execution_233 import CAMPAIGNS,run_campaign_probe,run_six_campaign_research_cycle,validate_research_cycle_results

def test_all_six_campaigns_execute_and_validate():
 r=run_six_campaign_research_cycle(run_id="test",created_at="2026-12-22T00:00:00+00:00")
 assert r.completed_campaign_ids==CAMPAIGNS and not r.failed_campaign_ids
 assert validate_research_cycle_results(r)

@pytest.mark.parametrize("campaign",CAMPAIGNS)
def test_each_probe_has_computed_output(campaign):
 p=run_campaign_probe(campaign)
 assert p.status=="COMPLETED" and p.operation_count>0 and p.output

def test_unknown_campaign_and_invalid_budget_rejected():
 with pytest.raises(ValueError): run_campaign_probe("unknown")
 with pytest.raises(ValueError): run_campaign_probe(CAMPAIGNS[0],operation_limit=0)

def test_fixed_timestamp_makes_cycle_deterministic():
 kw=dict(run_id="same",created_at="2026-12-22T00:00:00+00:00")
 assert run_six_campaign_research_cycle(**kw).results_sha256==run_six_campaign_research_cycle(**kw).results_sha256

def test_tampering_and_proof_promotion_rejected():
 r=run_six_campaign_research_cycle(run_id="safe",created_at="2026-12-22T00:00:00+00:00")
 with pytest.raises(ValueError): validate_research_cycle_results(replace(r,theorem_resolution="SOLVED"))

def test_results_are_unverified_and_not_reproduced():
 r=run_six_campaign_research_cycle(run_id="safe",created_at="2026-12-22T00:00:00+00:00")
 assert all(d.evidence_state=="UNVERIFIED" and d.independent_reproduction=="NOT_SUBMITTED" for d in r.campaign_dossiers)
 assert r.proof_validity=="NOT_VERIFIED" and r.theorem_resolution=="NOT_ASSESSED" and not r.claim_state_mutated

def test_failed_campaign_is_retained(monkeypatch):
 import imia.six_campaign_research_execution_233 as m
 monkeypatch.setitem(m._PROBES,CAMPAIGNS[0],lambda limit: (_ for _ in ()).throw(RuntimeError("test failure")))
 r=m.run_six_campaign_research_cycle(run_id="failed",created_at="2026-12-22T00:00:00+00:00")
 assert r.failed_campaign_ids==(CAMPAIGNS[0],) and r.campaign_dossiers[0].status=="EXECUTION_FAILED"
 assert validate_research_cycle_results(r)
