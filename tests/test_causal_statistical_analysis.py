import unittest
from imia.causal_statistical_analysis import CausalStatisticalAnalyzer, CausalAnalysisError

class CausalStatisticalAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.engine=CausalStatisticalAnalyzer()
        # Two strata, equal representation, constant within-arm outcomes.
        self.rows=[
          {"t":0,"y":10,"age":"young"},{"t":1,"y":15,"age":"young"},
          {"t":0,"y":20,"age":"old"},{"t":1,"y":25,"age":"old"}]
        self.args=dict(study_id="trial-1",treatment="t",outcome="y",
          covariates=["age"],dag_nodes=["age","t","y"],
          dag_edges=[["age","t"],["age","y"],["t","y"]],
          backdoor_adjusters=["age"],rows=self.rows,
          preregistered_plan={"primary_outcome":"y","estimator":"stratified standardization"},
          max_unmeasured_bias=1.0)
    def tearDown(self): self.engine.close()
    def test_stratified_ate(self):
        r=self.engine.analyze(**self.args)
        self.assertAlmostEqual(r["adjusted_average_treatment_effect"],5.0)
        self.assertEqual(r["sample_size"],4)
    def test_sensitivity_envelope(self):
        r=self.engine.analyze(**self.args)
        self.assertEqual(r["unmeasured_confounding_sensitivity"]["bias_adjusted_effect_range"],[4.0,6.0])
    def test_rejects_dag_cycle(self):
        a=dict(self.args); a["dag_edges"]=[["age","t"],["t","y"],["y","age"]]
        with self.assertRaises(CausalAnalysisError): self.engine.analyze(**a)
    def test_rejects_overlap_failure(self):
        a=dict(self.args); a["rows"]=[{"t":0,"y":1,"age":"a"},{"t":1,"y":2,"age":"b"}]
        with self.assertRaises(CausalAnalysisError): self.engine.analyze(**a)
    def test_requires_both_arms(self):
        a=dict(self.args); a["rows"]=[{"t":0,"y":1,"age":"a"},{"t":0,"y":2,"age":"a"}]
        with self.assertRaises(CausalAnalysisError): self.engine.analyze(**a)
    def test_rejects_missing_adjuster(self):
        a=dict(self.args); a["backdoor_adjusters"]=["unmeasured"]
        with self.assertRaises(CausalAnalysisError): self.engine.analyze(**a)
    def test_claim_not_resolved(self):
        r=self.engine.analyze(**self.args)
        self.assertFalse(r["claim_state_changed"])
        self.assertFalse(r["scientific_resolution_established"])
    def test_ledger_integrity(self):
        self.engine.analyze(**self.args)
        self.assertTrue(self.engine.verify_ledger()["valid"])

if __name__=="__main__": unittest.main()
