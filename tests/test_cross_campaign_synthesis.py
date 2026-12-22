import unittest
from datetime import datetime, timezone
from imia.cross_campaign_synthesis import CrossCampaignKnowledgeSynthesizer, SynthesisError


def obs(cid, campaign, source, polarity="AFFIRMS", discipline="physics", value="yes", tags=None):
    return {"claim_id":cid,"campaign_id":campaign,"proposition_key":"p1","polarity":polarity,
        "discipline":discipline,"independence_key":source,"value":value,"scope":"lab",
        "evidence_refs":["evidence:"+cid],"concept_tags":tags or ["energy"]}


class CrossCampaignSynthesisTests(unittest.TestCase):
    def setUp(self):
        self.engine=CrossCampaignKnowledgeSynthesizer()

    def tearDown(self):
        self.engine.close()

    def test_independent_agreement(self):
        r=self.engine.synthesize(synthesis_id="s1",observations=[
            obs("c1","a","cohort-a"),obs("c2","b","cohort-b")])
        self.assertEqual(r["proposition_syntheses"][0]["status"],"CROSS_SOURCE_AGREEMENT")

    def test_same_source_is_not_independent(self):
        r=self.engine.synthesize(synthesis_id="s2",observations=[
            obs("c1","a","same"),obs("c2","b","same")])
        self.assertEqual(r["proposition_syntheses"][0]["status"],"AGREEMENT_INSUFFICIENT_INDEPENDENCE")
        self.assertEqual(len(r["replication_recommendations"]),1)

    def test_conflicting_polarities_flag_replication(self):
        r=self.engine.synthesize(synthesis_id="s3",observations=[
            obs("c1","a","one"),obs("c2","b","two","NEGATES")])
        self.assertEqual(r["proposition_syntheses"][0]["status"],"CONTRADICTORY_OBSERVATIONS")
        self.assertEqual(r["replication_recommendations"][0]["execution_authorized"],False)

    def test_cross_discipline_tag_connection(self):
        a=obs("c1","a","one",discipline="physics")
        b=obs("c2","b","two",discipline="biology")
        b["proposition_key"]="p2"
        r=self.engine.synthesize(synthesis_id="s4",observations=[a,b])
        self.assertEqual(len(r["cross_disciplinary_connections"]),1)
        self.assertFalse(r["cross_disciplinary_connections"][0]["hypothesis_accepted"])

    def test_gap_feedback_is_advisory(self):
        r=self.engine.synthesize(synthesis_id="s5",observations=[obs("c1","a","one")],
            unresolved_gaps=[{"gap_id":"g1","description":"missing mechanism","concept_tags":["energy"]}])
        self.assertFalse(r["controls"]["portfolio_updated"])
        self.assertEqual(len(r["unresolved_gap_feedback"]),1)

    def test_duplicate_claim_ids_rejected(self):
        with self.assertRaises(SynthesisError):
            self.engine.synthesize(synthesis_id="s6",observations=[obs("c1","a","one"),obs("c1","b","two")])

    def test_missing_independence_key_rejected(self):
        item=obs("c1","a","one"); item["independence_key"]=""
        with self.assertRaises(SynthesisError):
            self.engine.synthesize(synthesis_id="s7",observations=[item])

    def test_hash_ledger_verifies(self):
        self.engine.synthesize(synthesis_id="s8",observations=[obs("c1","a","one")])
        self.assertTrue(self.engine.verify_ledger()["valid"])

    def test_claim_states_never_changed(self):
        r=self.engine.synthesize(synthesis_id="s9",observations=[obs("c1","a","one")])
        self.assertFalse(r["controls"]["claim_state_changed"])
        self.assertFalse(r["controls"]["scientific_truth_adjudicated"] if "scientific_truth_adjudicated" in r["controls"] else False)


if __name__=="__main__":
    unittest.main()
