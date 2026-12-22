import unittest
from imia.replication_meta_analysis import ScientificReplicationMetaAnalyzer, MetaAnalysisError

class ReplicationMetaAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.engine=ScientificReplicationMetaAnalyzer()
        self.studies=[
          {"study_id":"s1","cohort_id":"c1","dataset_digest":"d1","effect":1.0,"standard_error":0.2},
          {"study_id":"s2","cohort_id":"c2","dataset_digest":"d2","effect":1.2,"standard_error":0.2},
          {"study_id":"s3","cohort_id":"c3","dataset_digest":"d3","effect":0.8,"standard_error":0.2}]
        self.args=dict(synthesis_id="synth-1",studies=self.studies,
          preregistered_plan={"primary_effect":"mean difference","model":"random effects"},
          expected_direction="POSITIVE")
    def tearDown(self): self.engine.close()
    def test_pooled_estimate(self):
        r=self.engine.analyze(**self.args)
        self.assertAlmostEqual(r["random_effects_der_simonian_laird"]["estimate"],1.0)
    def test_directional_concordance(self):
        r=self.engine.analyze(**self.args)
        self.assertEqual(r["replication_consistency"]["directional_concordance_rate"],1.0)
        self.assertEqual(r["replication_consistency"]["state"],"DIRECTIONALLY_CONSISTENT")
    def test_detects_directional_disagreement(self):
        a=dict(self.args); a["studies"]=[dict(x) for x in self.studies]
        a["studies"][2]["effect"]=-0.8
        r=self.engine.analyze(**a)
        self.assertEqual(r["replication_consistency"]["state"],"CROSS_STUDY_DIRECTIONAL_DISAGREEMENT")
    def test_rejects_duplicate_cohort(self):
        a=dict(self.args); a["studies"]=[dict(x) for x in self.studies]
        a["studies"][1]["cohort_id"]="c1"
        with self.assertRaises(MetaAnalysisError): self.engine.analyze(**a)
    def test_rejects_duplicate_dataset(self):
        a=dict(self.args); a["studies"]=[dict(x) for x in self.studies]
        a["studies"][1]["dataset_digest"]="d1"
        with self.assertRaises(MetaAnalysisError): self.engine.analyze(**a)
    def test_requires_positive_standard_error(self):
        a=dict(self.args); a["studies"]=[dict(x) for x in self.studies]
        a["studies"][0]["standard_error"]=0
        with self.assertRaises(MetaAnalysisError): self.engine.analyze(**a)
    def test_leave_one_out(self):
        r=self.engine.analyze(**self.args)
        self.assertEqual(len(r["leave_one_study_out"]),3)
    def test_report_does_not_resolve_claim(self):
        r=self.engine.analyze(**self.args)
        self.assertFalse(r["claim_state_changed"])
        self.assertFalse(r["scientific_resolution_established"])
    def test_ledger_integrity(self):
        self.engine.analyze(**self.args)
        self.assertTrue(self.engine.verify_ledger()["valid"])

if __name__=="__main__": unittest.main()
