import unittest
from imia.discriminating_experiment import DiscriminatingExperimentDesigner, ExperimentDesignError

def exp(eid, likelihoods, cost=1, feasibility=1, risk=0):
    return {"experiment_id":eid,"question":"Which hypothesis predicts the result?","variables":["temperature"],
      "controls":["pressure"],"measurement_method":"calibrated sensor","outcome_likelihoods":likelihoods,
      "cost":cost,"feasibility":feasibility,"risk":risk}

class DiscriminatingExperimentTests(unittest.TestCase):
    def setUp(self):
        self.engine=DiscriminatingExperimentDesigner()
        self.priors={"H1":0.5,"H2":0.5}
        self.perfect={"H1":{"A":1,"B":0},"H2":{"A":0,"B":1}}
        self.none={"H1":{"A":0.5,"B":0.5},"H2":{"A":0.5,"B":0.5}}
    def tearDown(self): self.engine.close()
    def design(self, xs):
        return self.engine.design(finding_id="f1",claim_ids=["c1","c2"],hypotheses=["H1","H2"],priors=self.priors,experiments=xs)
    def test_perfect_discriminator_one_bit(self):
        self.assertAlmostEqual(self.design([exp("p",self.perfect)])["ranked_experiments"][0]["expected_information_gain_bits"],1)
    def test_uninformative_zero_bits(self):
        self.assertAlmostEqual(self.design([exp("n",self.none)])["ranked_experiments"][0]["expected_information_gain_bits"],0)
    def test_cost_feasibility_risk_ranking(self):
        r=self.design([exp("costly",self.perfect,cost=10),exp("efficient",self.perfect,cost=1,feasibility=.9,risk=.1)])
        self.assertEqual(r["ranked_experiments"][0]["experiment_id"],"efficient")
    def test_invalid_priors(self):
        with self.assertRaises(ExperimentDesignError):
            self.engine.design(finding_id="f",claim_ids=["a","b"],hypotheses=["H1","H2"],priors={"H1":.2,"H2":.2},experiments=[exp("x",self.perfect)])
    def test_likelihood_sum_validation(self):
        with self.assertRaises(ExperimentDesignError):
            self.design([exp("bad",{"H1":{"A":.2,"B":.2},"H2":{"A":0,"B":1}})])
    def test_outcome_sets_must_match(self):
        with self.assertRaises(ExperimentDesignError):
            self.design([exp("bad",{"H1":{"A":1},"H2":{"B":1}})])
    def test_proposal_does_not_execute_or_transition(self):
        r=self.design([exp("p",self.perfect)])
        self.assertFalse(r["experiment_executed"]); self.assertFalse(r["claim_state_changed"])
        self.assertEqual(r["decision"],"HUMAN_PROTOCOL_REVIEW_REQUIRED")
    def test_ledger_verifies(self):
        self.design([exp("p",self.perfect)])
        self.assertTrue(self.engine.verify_ledger()["valid"])

if __name__=="__main__": unittest.main()
