import unittest
from imia.cross_claim_consistency import CrossClaimConsistencyEngine, ConsistencyError


def claim(cid, campaign, polarity="AFFIRMS", value=True, assumptions=None, **extra):
    return {"claim_id":cid,"campaign_id":campaign,"proposition_key":"water.boils.at",
            "polarity":polarity,"value":value,"scope":"sea-level",
            "assumptions":assumptions or [],"evidence_refs":[cid+":evidence"],**extra}


class CrossClaimConsistencyTests(unittest.TestCase):
    def setUp(self):
        self.engine=CrossClaimConsistencyEngine()

    def tearDown(self):
        self.engine.close()

    def test_opposing_polarities_flag_direct_contradiction(self):
        report=self.engine.analyze([claim("c1","campaign-a"),
                                    claim("c2","campaign-b","NEGATES")])
        self.assertEqual(report["summary"]["direct_contradictions"],1)
        self.assertFalse(report["findings"][0]["truth_adjudicated"])

    def test_same_claim_content_is_not_mistaken_for_independent_proof(self):
        report=self.engine.analyze([claim("c1","a"),claim("c2","b")])
        self.assertEqual(report["summary"]["duplicate_or_corroborating"],1)

    def test_distinct_values_need_explicit_exclusivity(self):
        a=claim("c1","a",value=90)
        b=claim("c2","b",value=100)
        report=self.engine.analyze([a,b])
        self.assertEqual(report["summary"]["potential_value_conflicts"],1)
        a["exclusive_values"]=[100]
        report=self.engine.analyze([a,b])
        self.assertEqual(report["summary"]["direct_contradictions"],1)

    def test_assumption_conflict_detected_across_different_claims(self):
        a=claim("c1","a",assumptions=[{"key":"temperature_scale","value":"C"}])
        b=claim("c2","b",assumptions=[{"key":"temperature_scale","value":"F"}])
        b["proposition_key"]="water.density"
        report=self.engine.analyze([a,b])
        self.assertEqual(report["summary"]["assumption_conflicts"],1)

    def test_disjoint_scopes_are_not_compared(self):
        a=claim("c1","a")
        b=claim("c2","b","NEGATES")
        b["scope"]="high-pressure"
        report=self.engine.analyze([a,b])
        self.assertEqual(report["finding_count"],0)

    def test_reconciliation_is_design_prompt_not_execution(self):
        report=self.engine.analyze([claim("c1","a"),claim("c2","b","NEGATES")])
        rec=report["findings"][0]["reconciliation"]
        self.assertFalse(rec["experiment_executed"])
        self.assertFalse(rec["claim_state_changed"])

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ConsistencyError):
            self.engine.analyze([claim("c1","a"),claim("c1","b")])

    def test_append_only_ledger_verifies(self):
        self.engine.analyze([claim("c1","a"),claim("c2","b","NEGATES")])
        self.assertTrue(self.engine.verify_ledger()["valid"])


if __name__=="__main__":
    unittest.main()
