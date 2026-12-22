import unittest
from imia.research_portfolio_optimizer import ResearchPortfolioOptimizer, PortfolioError

WEIGHTS={"novelty":0.15,"impact":0.25,"information_gain":0.2,
         "feasibility":0.15,"evidence_gap":0.15,"urgency":0.1}

def project(pid, cost, domain="math", deps=None, value=0.8, risk=0.1):
    return {"project_id":pid,"domain":domain,"cost":cost,"dependencies":deps or [],
      "novelty":value,"impact":value,"information_gain":value,
      "feasibility":value,"evidence_gap":value,"urgency":value,"risk":risk,
      "evidence_refs":["evidence:"+pid]}

class ResearchPortfolioOptimizerTests(unittest.TestCase):
    def setUp(self): self.engine=ResearchPortfolioOptimizer()
    def tearDown(self): self.engine.close()
    def run_plan(self, projects, budget=10, **kwargs):
        return self.engine.optimize(portfolio_id="test",projects=projects,budget=budget,
          weights=WEIGHTS,preregistered_policy={"policy":"test"},**kwargs)
    def test_respects_budget(self):
        r=self.run_plan([project("a",6),project("b",6)],budget=10)
        self.assertLessEqual(r["allocated_cost"],10)
    def test_selects_high_utility_candidate(self):
        r=self.run_plan([project("low",5,value=.2),project("high",5,value=.9)])
        self.assertIn("high",r["selected_project_ids"])
    def test_includes_prerequisite(self):
        r=self.run_plan([project("root",2),project("dependent",3,deps=["root"])],budget=5)
        self.assertEqual(r["selected_project_ids"],["root","dependent"])
    def test_rejects_unknown_dependency(self):
        with self.assertRaises(PortfolioError):
            self.run_plan([project("a",2,deps=["missing"])])
    def test_rejects_dependency_cycle(self):
        with self.assertRaises(PortfolioError):
            self.run_plan([project("a",2,deps=["b"]),project("b",2,deps=["a"])])
    def test_domain_cap(self):
        r=self.run_plan([project("a",2),project("b",2),project("c",2,"biology")],
          budget=10,max_projects_per_domain=1)
        self.assertLessEqual(r["domain_allocation"].get("math",0),1)
    def test_rejects_invalid_weights(self):
        with self.assertRaises(PortfolioError):
            self.engine.optimize(portfolio_id="x",projects=[project("a",1)],budget=1,
              weights={k:1 for k in WEIGHTS})
    def test_rejects_negative_budget(self):
        with self.assertRaises(PortfolioError):
            self.run_plan([project("a",1)],budget=-1)
    def test_no_resource_commit_or_claim_transition(self):
        r=self.run_plan([project("a",1)])
        self.assertFalse(r["resources_committed"])
        self.assertFalse(r["claim_state_changed"])
    def test_ledger_integrity(self):
        self.run_plan([project("a",1)])
        self.assertTrue(self.engine.verify_ledger()["valid"])

if __name__=="__main__": unittest.main()
