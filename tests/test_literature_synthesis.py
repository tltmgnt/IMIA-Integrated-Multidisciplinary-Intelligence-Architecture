import unittest
from datetime import datetime, timezone

from imia.literature_synthesis import LiteratureSynthesisEngine, LiteratureSynthesisError


class LiteratureSynthesisTests(unittest.TestCase):
    def setUp(self):
        self.engine = LiteratureSynthesisEngine()
        self.now = datetime(2026, 12, 22, tzinfo=timezone.utc)
        self.retrieval = {"report_id":"retrieval-1","records":[
            {"source_id":"doi:10.1/a","title":"Study A","publication_year":2024,
             "doi":"10.1/a","url":"https://example.org/a","record_digest":"a"*64,
             "abstract":"Abstract A","abstract_available":True},
            {"source_id":"doi:10.1/b","title":"Study B","publication_year":2025,
             "doi":"10.1/b","url":"https://example.org/b","record_digest":"b"*64,
             "abstract":"Abstract B","abstract_available":True}]}
        self.directions = [{"direction_id":"D1","research_question":"Does mechanism X improve outcome Y?",
            "disciplines":["biology"],"proposition_keys":["X->Y"],"source_refs":["doi:10.1/a"]}]
        self.claims = [
            {"claim_id":"C1","source_id":"doi:10.1/a","excerpt":"X improved Y in cohort A.",
             "proposition_key":"X->Y","polarity":"SUPPORTS","direction_ids":["D1"],
             "scope":"human cohort","method":"randomized trial","population":"cohort A",
             "independence_group":"study-A"},
            {"claim_id":"C2","source_id":"doi:10.1/b","excerpt":"X improved Y in cohort B.",
             "proposition_key":"X->Y","polarity":"SUPPORTS","direction_ids":["D1"],
             "scope":"human cohort","method":"controlled study","population":"cohort B",
             "independence_group":"study-B"}]

    def tearDown(self):
        self.engine.close()

    def run_report(self, claims=None):
        return self.engine.synthesize(synthesis_id="S1", directions=self.directions,
            retrieval_report=self.retrieval, claim_annotations=self.claims if claims is None else claims,
            now=self.now)

    def test_convergent_findings_and_citations(self):
        report = self.run_report()
        comparison = report["comparisons"][0]
        self.assertEqual(comparison["status"], "CONVERGENT_DIRECT_FINDINGS_REQUIRES_REVIEW")
        self.assertEqual(comparison["declared_independence_groups"], 2)
        self.assertFalse(comparison["source_independence_verified"])
        dossier = report["direction_dossiers"][0]
        self.assertEqual(dossier["source_count"], 2)
        self.assertEqual(dossier["claim_annotations"][0]["doi"], "10.1/a")

    def test_direct_conflict(self):
        claims = [dict(self.claims[0]), dict(self.claims[1], polarity="CONTRADICTS")]
        self.assertEqual(self.run_report(claims)["comparisons"][0]["status"],
                         "CONFLICTING_DIRECT_FINDINGS")

    def test_inferred_claim_not_counted_as_direct(self):
        claims = [dict(self.claims[0], evidence_mode="INFERRED")]
        report = self.run_report(claims)
        self.assertEqual(report["direction_dossiers"][0]["direct_claim_count"], 0)
        self.assertEqual(report["comparisons"][0]["direct_claim_ids"], [])
        self.assertTrue(report["knowledge_graph"]["inferred_edges_are_not_counted_as_direct_evidence"])
        self.assertTrue(any(e["evidence_mode"]=="INFERRED" for e in report["knowledge_graph"]["edges"]))

    def test_single_declared_group_is_not_corroboration(self):
        claims = [dict(self.claims[0]), dict(self.claims[1], independence_group="study-A")]
        self.assertEqual(self.run_report(claims)["comparisons"][0]["status"],
                         "SINGLE_GROUP_OR_INSUFFICIENT_CORROBORATION")

    def test_scope_is_part_of_comparison_key(self):
        claims = [dict(self.claims[0]), dict(self.claims[1], scope="in vitro")]
        self.assertEqual(len(self.run_report(claims)["comparisons"]), 2)

    def test_missing_claims_produce_gap(self):
        report = self.run_report([])
        self.assertIn("NO_CLAIMS_MAPPED_TO_DIRECTION",
                      report["direction_dossiers"][0]["evidence_gaps"])

    def test_unknown_source_rejected(self):
        with self.assertRaises(LiteratureSynthesisError):
            self.run_report([dict(self.claims[0], source_id="missing")])

    def test_unknown_direction_rejected(self):
        with self.assertRaises(LiteratureSynthesisError):
            self.run_report([dict(self.claims[0], direction_ids=["D-UNKNOWN"])])

    def test_duplicate_claim_id_rejected(self):
        with self.assertRaises(LiteratureSynthesisError):
            self.run_report([self.claims[0], dict(self.claims[1], claim_id="C1")])

    def test_empty_excerpt_rejected(self):
        with self.assertRaises(LiteratureSynthesisError):
            self.run_report([dict(self.claims[0], excerpt="  ")])

    def test_append_only_ledger_verifies(self):
        self.run_report()
        self.run_report()
        self.assertEqual(self.engine.verify_ledger()["records_checked"], 2)
        with self.assertRaises(Exception):
            self.engine.db.execute("DELETE FROM literature_synthesis_reports")

    def test_missing_source_report_records_rejected(self):
        with self.assertRaises(LiteratureSynthesisError):
            self.engine.synthesize(synthesis_id="S2", directions=self.directions,
                retrieval_report={"report_id":"empty","records":[]},
                claim_annotations=self.claims, now=self.now)


if __name__ == "__main__":
    unittest.main()
