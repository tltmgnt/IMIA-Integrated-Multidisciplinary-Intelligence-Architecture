import unittest
from imia.cross_campaign_synthesis import CrossCampaignKnowledgeSynthesizer
from imia.evidence_driven_portfolio_adapter import EvidenceDrivenPortfolioAdapter, PortfolioAdaptationError
from imia.research_portfolio_optimizer import DIMENSIONS


WEIGHTS={k:1/6 for k in DIMENSIONS}
PROJECT={"project_id":"p1","domain":"physics","cost":10,"dependencies":[],
 "novelty":0.5,"impact":0.5,"information_gain":0.5,"feasibility":0.5,
 "evidence_gap":0.5,"urgency":0.5,"risk":0.1,"evidence_refs":["e1"],
 "proposition_keys":["prop-a"],"gap_ids":["gap-a"]}


def synthesis(status="CONTRADICTORY_OBSERVATIONS"):
    engine=CrossCampaignKnowledgeSynthesizer()
    report=engine.synthesize(synthesis_id="s1",observations=[
      {"claim_id":"c1","campaign_id":"a","proposition_key":"prop-a","polarity":"AFFIRMS",
       "discipline":"physics","independence_key":"cohort-a","scope":"lab"},
      {"claim_id":"c2","campaign_id":"b","proposition_key":"prop-a","polarity":"NEGATES" if status=="CONTRADICTORY_OBSERVATIONS" else "AFFIRMS",
       "discipline":"physics","independence_key":"cohort-b","scope":"lab"}],
      unresolved_gaps=[{"gap_id":"gap-a","description":"missing mechanism","concept_tags":[]}])
    engine.close()
    return report


class EvidenceDrivenPortfolioAdapterTests(unittest.TestCase):
    def setUp(self): self.adapter=EvidenceDrivenPortfolioAdapter()
    def tearDown(self): self.adapter.close()

    def test_contradiction_increases_urgency_and_information_gain(self):
        r=self.adapter.adapt(synthesis_report=synthesis(),projects=[PROJECT],portfolio_id="p",
            budget=10,weights=WEIGHTS)
        change=r["project_adjustments"][0]["adjustments"]
        self.assertGreater(change["urgency"]["after"],0.5)
        self.assertGreater(change["information_gain"]["after"],0.5)

    def test_advisory_gap_increases_evidence_gap(self):
        r=self.adapter.adapt(synthesis_report=synthesis(),projects=[PROJECT],portfolio_id="p",
            budget=10,weights=WEIGHTS)
        self.assertGreater(r["project_adjustments"][0]["adjustments"]["evidence_gap"]["after"],0.5)

    def test_unlinked_project_is_unchanged(self):
        p=dict(PROJECT,proposition_keys=["other"],gap_ids=[])
        r=self.adapter.adapt(synthesis_report=synthesis(),projects=[p],portfolio_id="p",
            budget=10,weights=WEIGHTS)
        self.assertEqual(r["adapted_projects"][0]["urgency"],0.5)

    def test_invalid_source_hash_rejected(self):
        report=synthesis(); report["record_hash"]="f"*64
        with self.assertRaises(PortfolioAdaptationError):
            self.adapter.adapt(synthesis_report=report,projects=[PROJECT],portfolio_id="p",
                budget=10,weights=WEIGHTS)

    def test_unsupported_policy_key_rejected(self):
        with self.assertRaises(PortfolioAdaptationError):
            self.adapter.adapt(synthesis_report=synthesis(),projects=[PROJECT],portfolio_id="p",
                budget=10,weights=WEIGHTS,policy={"magic":1})

    def test_policy_delta_bounded(self):
        with self.assertRaises(PortfolioAdaptationError):
            self.adapter.adapt(synthesis_report=synthesis(),projects=[PROJECT],portfolio_id="p",
                budget=10,weights=WEIGHTS,policy={"contradiction_urgency_delta":0.9})

    def test_human_authorization_required(self):
        r=self.adapter.adapt(synthesis_report=synthesis(),projects=[PROJECT],portfolio_id="p",
            budget=10,weights=WEIGHTS)
        self.assertFalse(r["governance"]["resources_committed"])
        self.assertFalse(r["governance"]["projects_started"])

    def test_append_only_ledger_verifies(self):
        self.adapter.adapt(synthesis_report=synthesis(),projects=[PROJECT],portfolio_id="p",
            budget=10,weights=WEIGHTS)
        self.assertTrue(self.adapter.verify_ledger()["valid"])

    def test_invalid_synthesis_schema_rejected(self):
        with self.assertRaises(PortfolioAdaptationError):
            self.adapter.adapt(synthesis_report={},projects=[PROJECT],portfolio_id="p",
                budget=10,weights=WEIGHTS)


if __name__=="__main__": unittest.main()
