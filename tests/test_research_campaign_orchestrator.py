import unittest
from imia.reproduction_engine import ReproductionEngine
from imia.research_campaign_orchestrator import ResearchCampaignOrchestrator, CampaignError

def manifest(eid="exp-1"):
    return {"experiment_id":eid,"claim_id":"claim-1",
      "code_digest":"sha256:"+"a"*64,"dataset_digest":"sha256:"+"b"*64,
      "environment_digest":"sha256:"+"c"*64,"expected_output_digest":"sha256:"+"d"*64}

def portfolio():
    return {"schema":"imia.research-portfolio-optimization/1.0",
      "report_id":"portfolio-1",
      "decision":"HUMAN_REVIEW_AND_RESOURCE_AUTHORIZATION_REQUIRED",
      "selected_project_ids":["project-1"]}

class CampaignOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.reproduction=ReproductionEngine()
        self.engine=ResearchCampaignOrchestrator(self.reproduction)
        self.engine.create_campaigns(portfolio_report=portfolio(),
          campaign_plans={"project-1":{"campaign_id":"campaign-1",
          "experiments":[{"experiment_id":"exp-1","manifest":manifest()}]}})
    def tearDown(self):
        self.engine.close()
        self.reproduction.close()
    def approve(self):
        return self.engine.approve_campaign("campaign-1",{"scope":"execution"},
          lambda request:{"status":"ACCEPTED","campaign_id":request["campaign_id"],
            "decision":"APPROVE_EXECUTION",
            "receipt":{"reviewer":"reviewer-1","receipt_id":"receipt-1"}})
    def test_campaign_starts_proposed(self):
        self.assertEqual(self.engine.state("campaign-1")["state"],"PROPOSED")
    def test_requires_complete_portfolio_plan_coverage(self):
        with self.assertRaises(CampaignError):
            self.engine.create_campaigns(portfolio_report=portfolio(),campaign_plans={})
    def test_requires_approval_before_execution(self):
        with self.assertRaises(CampaignError):
            self.engine.execute_experiment("campaign-1","exp-1",lambda m:{"value":1},executor_id="runner")
    def test_rejects_wrong_approval_campaign(self):
        with self.assertRaises(CampaignError):
            self.engine.approve_campaign("campaign-1",{},lambda r:{
              "status":"ACCEPTED","campaign_id":"other","decision":"APPROVE_EXECUTION",
              "receipt":{"reviewer":"r","receipt_id":"x"}})
    def test_approved_campaign_executes_through_reproduction_engine(self):
        self.approve()
        result=self.engine.execute_experiment("campaign-1","exp-1",
          lambda m:{"value":1},executor_id="runner-1")
        self.assertEqual(result["reproduction_status"],"FAILED")
        self.assertEqual(self.engine.state("campaign-1")["state"],"EXECUTION_RECORDED")
    def test_prevents_duplicate_execution(self):
        self.approve()
        self.engine.execute_experiment("campaign-1","exp-1",lambda m:{"value":1},executor_id="runner")
        with self.assertRaises(CampaignError):
            self.engine.execute_experiment("campaign-1","exp-1",lambda m:{"value":1},executor_id="runner")
    def test_rejects_unknown_experiment(self):
        self.approve()
        with self.assertRaises(CampaignError):
            self.engine.execute_experiment("campaign-1","missing",lambda m:{},executor_id="runner")
    def test_ledger_verifies(self):
        self.approve()
        self.assertTrue(self.engine.verify_ledger()["valid"])
    def test_no_claim_transition(self):
        self.approve()
        result=self.engine.execute_experiment("campaign-1","exp-1",lambda m:{"value":1},executor_id="runner")
        self.assertFalse(result["claim_state_changed"])

if __name__=="__main__": unittest.main()
