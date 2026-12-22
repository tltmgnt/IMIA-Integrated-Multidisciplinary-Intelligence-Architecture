import unittest
from datetime import datetime, timezone

from imia.research_opportunity_novelty import (
    ResearchOpportunityNoveltyAssessor, NoveltyAssessmentError
)


class NoveltyAssessmentTests(unittest.TestCase):
    def setUp(self):
        self.engine = ResearchOpportunityNoveltyAssessor()

    def tearDown(self):
        self.engine.close()

    def direction(self, **overrides):
        item = {"candidate_id":"d-1","research_question":"Does lattice topology control heat transport?",
            "disciplines":["materials science","physics"],"source_refs":["gap-1"],
            "concept_tags":["lattice topology","heat transport"],
            "proposition_keys":["P-HEAT-1"]}
        item.update(overrides)
        return item

    def work(self, **overrides):
        item = {"source_id":"paper-1","title":"A study of lattice topology",
            "publication_year":2024,"abstract":"A structured abstract describing the study.",
            "disciplines":["materials science"],"concept_tags":["lattice topology"],
            "proposition_keys":["P-HEAT-1"],"evidence_refs":["fig-2","table-1"],
            "doi":"10.1000/example","polarity":"SUPPORTS"}
        item.update(overrides)
        return item

    def works(self):
        return [self.work(source_id="p1"), self.work(source_id="p2", title="Second study",
            proposition_keys=["P-OTHER"], concept_tags=["heat transport"]),
            self.work(source_id="p3", title="Third study", proposition_keys=["P-THIRD"],
            concept_tags=["thermal conductivity"])]

    def assess(self, directions=None, records=None, **kwargs):
        return self.engine.assess(assessment_id="a1", directions=directions or [self.direction()],
            literature_records=self.works() if records is None else records, **kwargs)

    def test_shared_proposition_is_substantial_overlap(self):
        report = self.assess()
        self.assertEqual(report["dossiers"][0]["status"], "SUBSTANTIALLY_OVERLAPPING")
        self.assertIn("SHARED_PROPOSITION_KEY", report["dossiers"][0]["related_literature"][0]["match_types"])

    def test_contradictory_polarity_flags_contested(self):
        records = self.works()
        records[0]["polarity"] = "CONTRADICTS"
        report = self.assess(records=records)
        self.assertEqual(report["dossiers"][0]["status"], "CONTRADICTED_OR_CONTESTED")

    def test_no_matches_after_sufficient_coverage_is_potential_novelty(self):
        direction = self.direction(concept_tags=["new concept"], proposition_keys=["P-NEW"])
        records = [self.work(source_id="p1", concept_tags=["a"], proposition_keys=["x"]),
            self.work(source_id="p2", concept_tags=["b"], proposition_keys=["y"]),
            self.work(source_id="p3", concept_tags=["c"], proposition_keys=["z"])]
        report = self.assess(directions=[direction], records=records)
        self.assertEqual(report["dossiers"][0]["status"], "POTENTIALLY_NOVEL_NEEDS_REVIEW")
        self.assertFalse(report["governance"]["novelty_established"])

    def test_insufficient_coverage_does_not_inflate_novelty(self):
        report = self.assess(records=[self.work()])
        dossier = report["dossiers"][0]
        self.assertEqual(dossier["status"], "INSUFFICIENT_LITERATURE_COVERAGE")
        self.assertIsNone(dossier["novelty_signal"])

    def test_topic_overlap_without_proposition_overlap_is_unresolved_gap(self):
        direction = self.direction(proposition_keys=["different"])
        report = self.assess(directions=[direction])
        self.assertEqual(report["dossiers"][0]["status"], "ESTABLISHED_TOPIC_WITH_UNRESOLVED_GAP")

    def test_exact_title_match_detected(self):
        direction = self.direction(research_question="A study of lattice topology")
        report = self.assess(directions=[direction])
        self.assertIn("EXACT_NORMALIZED_TITLE", report["dossiers"][0]["related_literature"][0]["match_types"])

    def test_duplicate_source_ids_rejected(self):
        with self.assertRaises(NoveltyAssessmentError):
            self.assess(records=[self.work(source_id="same"), self.work(source_id="same")])

    def test_missing_locator_or_evidence_rejected(self):
        bad = self.work()
        bad["doi"] = ""
        bad["url"] = ""
        with self.assertRaises(NoveltyAssessmentError):
            self.assess(records=[bad])

    def test_duplicate_direction_ids_rejected(self):
        with self.assertRaises(NoveltyAssessmentError):
            self.assess(directions=[self.direction(), self.direction()])

    def test_ledger_integrity(self):
        self.assess()
        self.assertEqual(self.engine.verify_ledger()["records_checked"], 1)
        self.assertTrue(self.engine.verify_ledger()["valid"])

    def test_timezone_required(self):
        with self.assertRaises(NoveltyAssessmentError):
            self.assess(now=datetime(2026, 1, 1))


if __name__ == "__main__":
    unittest.main()
