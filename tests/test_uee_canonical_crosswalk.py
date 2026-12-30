import json
import unittest
from pathlib import Path

from scripts.validate_uee_canonical_crosswalk import validate

ROOT = Path(__file__).resolve().parents[1]


class CanonicalCrosswalkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = json.loads((ROOT / "docs/UEE_EVENTUALITY_MATRIX_V1.json").read_text())
        cls.catalog = json.loads((ROOT / "research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json").read_text())
        cls.crosswalk = json.loads((ROOT / "research/p-vs-np/eventuality/UEE_CANONICAL_CROSSWALK.json").read_text())

    def test_complete_many_to_many_inventory_shape(self):
        self.assertEqual(140, len(self.crosswalk["rows"]))
        self.assertEqual([s["id"] for s in self.matrix["scenarios"]],
                         [r["scenario_id"] for r in self.crosswalk["rows"]])
        self.assertEqual(160, len(self.catalog["events"]))

    def test_candidates_are_explicitly_non_authoritative(self):
        for row in self.crosswalk["rows"]:
            for link in row["candidate_event_links"]:
                self.assertEqual("LEXICAL_CANDIDATE_ONLY", link["relation"])
                self.assertIn(link["event_id"], {e["event_id"] for e in self.catalog["events"]})
                self.assertGreaterEqual(len(link["shared_terms"]), 2)

    def test_unreviewed_candidates_do_not_claim_coverage(self):
        self.assertEqual(0, self.crosswalk["counts"]["approved_links"])
        for row in self.crosswalk["rows"]:
            self.assertEqual("NOT_REVIEWED", row["review"]["status"])
            self.assertEqual([], row["approved_event_links"])

    def test_approval_requires_human_review_and_commit_bound_evidence(self):
        bad = json.loads(json.dumps(self.crosswalk))
        row = next(x for x in bad["rows"] if x["candidate_event_links"])
        row["approved_event_links"] = [{"event_id": row["candidate_event_links"][0]["event_id"], "rationale": "semantic match"}]
        row["relation_status"] = "REVIEWED_MAPPED"
        row["review"]["status"] = "APPROVED"
        self.assertTrue(any("approval requires reviewer" in e for e in validate(self.matrix, self.catalog, bad)))

    def test_unknown_event_reference_is_rejected(self):
        bad = json.loads(json.dumps(self.crosswalk))
        bad["rows"][0]["candidate_event_links"].append({
            "event_id": "E999", "relation": "LEXICAL_CANDIDATE_ONLY",
            "score": 0.5, "shared_terms": ["fake", "event"]
        })
        self.assertTrue(any("unknown canonical event E999" in e for e in validate(self.matrix, self.catalog, bad)))

    def test_duplicate_scenario_is_rejected(self):
        bad = json.loads(json.dumps(self.crosswalk))
        bad["rows"][1]["scenario_id"] = bad["rows"][0]["scenario_id"]
        self.assertTrue(any("cover each scenario exactly once" in e for e in validate(self.matrix, self.catalog, bad)))

    def test_summary_counts_are_integrity_checked(self):
        bad = json.loads(json.dumps(self.crosswalk))
        bad["counts"]["candidate_links"] += 1
        self.assertTrue(any("summary counts" in e for e in validate(self.matrix, self.catalog, bad)))


if __name__ == "__main__":
    unittest.main()
