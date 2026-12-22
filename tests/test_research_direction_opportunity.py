import unittest
from datetime import datetime, timezone

from imia.research_direction_opportunity import (
    ResearchDirectionOpportunityGenerator, ResearchOpportunityError, DIMENSIONS
)

WEIGHTS={d:1/len(DIMENSIONS) for d in DIMENSIONS}
METRICS={d:0.7 for d in DIMENSIONS}


class OpportunityDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.engine=ResearchDirectionOpportunityGenerator()
    def tearDown(self):
        self.engine.close()

    def gap(self, **overrides):
        item={"gap_id":"gap-1","description":"Mechanism linking thermal transport and material structure is unresolved",
            "disciplines":["materials science","physics"],"source_refs":["claim-1","study-2"],
            "metrics":METRICS,"risk":0.2,"estimated_cost":10}
        item.update(overrides)
        return item

    def test_gap_generates_ranked_auditable_direction(self):
        report=self.engine.discover(discovery_id="d1",unresolved_gaps=[self.gap()],
            scoring_weights=WEIGHTS,now=datetime(2026,1,1,tzinfo=timezone.utc))
        self.assertEqual(len(report["directions"]),1)
        direction=report["directions"][0]
        self.assertIn("What experiment",direction["research_question"])
        self.assertEqual(direction["rank"],1)
        self.assertFalse(report["governance"]["research_started"])

    def test_cross_disciplinary_link_generates_question(self):
        link={"connection_id":"link-1","concept_tag":"energy transfer",
            "disciplines":["biology","engineering"],"claim_ids":["c1","c2"],
            "metrics":METRICS,"risk":0.1,"estimated_cost":5}
        report=self.engine.discover(discovery_id="d",unresolved_gaps=[],
            cross_disciplinary_connections=[link],scoring_weights=WEIGHTS)
        self.assertEqual(report["directions"][0]["source_type"],"CROSS_DISCIPLINARY_CONNECTION")

    def test_duplicate_questions_merge_provenance(self):
        gap=self.gap(research_question="Test whether mechanism X explains outcome Y")
        link={"connection_id":"l1","concept_tag":"x","disciplines":["a","b"],
            "research_question":"test whether mechanism x explains outcome y",
            "source_refs":["source-l"],"metrics":METRICS,"risk":0.1,"estimated_cost":5}
        report=self.engine.discover(discovery_id="d",unresolved_gaps=[gap],
            cross_disciplinary_connections=[link],scoring_weights=WEIGHTS)
        self.assertEqual(report["unique_candidate_count"],1)
        self.assertIn("source-l",report["directions"][0]["source_refs"])

    def test_existing_direction_suppressed(self):
        gap=self.gap(research_question="Test the thermal transport mechanism")
        report=self.engine.discover(discovery_id="d",unresolved_gaps=[gap],
            existing_directions=[{"research_question":"test the thermal transport mechanism"}],
            scoring_weights=WEIGHTS)
        self.assertEqual(report["directions"],[])
        self.assertEqual(report["duplicate_existing_count"],1)

    def test_ranking_prefers_better_utility_per_cost(self):
        a=self.gap(gap_id="a",estimated_cost=20,metrics={d:0.4 for d in DIMENSIONS})
        b=self.gap(gap_id="b",estimated_cost=5,metrics={d:0.8 for d in DIMENSIONS})
        report=self.engine.discover(discovery_id="d",unresolved_gaps=[a,b],scoring_weights=WEIGHTS)
        self.assertEqual(report["directions"][0]["source_id"],"b")

    def test_invalid_weights_rejected(self):
        bad=dict(WEIGHTS);bad["impact"]=2
        with self.assertRaises(ResearchOpportunityError):
            self.engine.discover(discovery_id="d",unresolved_gaps=[],scoring_weights=bad)

    def test_missing_metric_rejected(self):
        bad=self.gap(metrics={"novelty":0.5})
        with self.assertRaises(ResearchOpportunityError):
            self.engine.discover(discovery_id="d",unresolved_gaps=[bad],scoring_weights=WEIGHTS)

    def test_empty_provenance_rejected(self):
        bad=self.gap(source_refs=[])
        with self.assertRaises(ResearchOpportunityError):
            self.engine.discover(discovery_id="d",unresolved_gaps=[bad],scoring_weights=WEIGHTS)

    def test_ledger_integrity(self):
        self.engine.discover(discovery_id="d",unresolved_gaps=[self.gap()],scoring_weights=WEIGHTS)
        self.assertTrue(self.engine.verify_ledger()["valid"])
        self.assertEqual(self.engine.verify_ledger()["records_checked"],1)

    def test_candidate_limit_retains_remaining(self):
        gaps=[self.gap(gap_id=str(i),research_question="Research question number "+str(i)) for i in range(3)]
        report=self.engine.discover(discovery_id="d",unresolved_gaps=gaps,
            scoring_weights=WEIGHTS,max_directions=2)
        self.assertEqual(len(report["directions"]),2)
        self.assertEqual(len(report["below_display_cutoff"]),1)


if __name__=="__main__":
    unittest.main()
