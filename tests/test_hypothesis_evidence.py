import unittest
from datetime import datetime, timezone, timedelta
from imia.hypothesis_evidence import EvidenceWeightedRevalidation, HypothesisEvidenceError


class EvidenceWeightedRevalidationTests(unittest.TestCase):
    def setUp(self):
        self.store = EvidenceWeightedRevalidation()
        self.now = datetime(2026, 12, 22, tzinfo=timezone.utc)
        self.base = dict(claim_id="claim-1", hypothesis_id="hyp-1",
                         source_digest="a" * 64)
    def tearDown(self):
        self.store.close()
    def add(self, evidence_id, outcome, quality=1.0, independence=1.0, days=0):
        return self.store.add_evidence(
            evidence_id=evidence_id, outcome=outcome, quality=quality,
            independence=independence, source_ref="run:" + evidence_id,
            recorded_at=self.now - timedelta(days=days), **self.base)
    def test_supporting_evidence_is_weighted_but_not_proof(self):
        self.add("e1", "SUPPORTS", .8, .5)
        report = self.store.assess(claim_id="claim-1", hypothesis_id="hyp-1",
                                   now=self.now)
        self.assertEqual(report["state"], "SUPPORT_WEIGHT_PREDOMINANT")
        self.assertFalse(report["epistemic_limits"] == [])
        self.assertIsNone(report["revalidation_event"])
    def test_contradictory_evidence_triggers_revalidation(self):
        self.add("e1", "CONTRADICTS")
        report = self.store.assess(claim_id="claim-1", hypothesis_id="hyp-1",
                                   now=self.now)
        self.assertTrue(report["revalidation_recommended"])
        self.assertFalse(report["revalidation_event"]["automatic_invalidation"])
    def test_mixed_evidence_remains_unresolved(self):
        self.add("e1", "SUPPORTS")
        self.add("e2", "CONTRADICTS")
        report = self.store.assess(claim_id="claim-1", hypothesis_id="hyp-1",
                                   now=self.now)
        self.assertEqual(report["state"], "MIXED_OR_UNRESOLVED_EVIDENCE")
    def test_stale_evidence_is_flagged(self):
        self.add("e1", "SUPPORTS", days=20)
        report = self.store.assess(claim_id="claim-1", hypothesis_id="hyp-1",
            now=self.now, stale_after_days=10)
        self.assertEqual(report["state"], "REVALIDATION_REQUIRED_STALE_OR_MISSING_EVIDENCE")
    def test_no_evidence_generates_event(self):
        report = self.store.assess(claim_id="claim-1", hypothesis_id="hyp-1",
                                   now=self.now)
        self.assertEqual(report["state"], "NO_EVIDENCE")
        self.assertIsNotNone(report["revalidation_event"])
    def test_rejects_invalid_weight(self):
        with self.assertRaises(HypothesisEvidenceError):
            self.add("e1", "SUPPORTS", 1.2)
    def test_requires_matching_governance_receipt(self):
        self.add("e1", "CONTRADICTS")
        event = self.store.assess(claim_id="claim-1", hypothesis_id="hyp-1",
                                  now=self.now)["revalidation_event"]
        accepted = self.store.submit_revalidation(
            event, lambda e: {"status": "ACCEPTED", "event_id": e["event_id"],
                              "receipt": {"ticket": "gov-123"}})
        self.assertEqual(accepted["status"], "ACCEPTED")
        with self.assertRaises(HypothesisEvidenceError):
            self.store.submit_revalidation(event, lambda e: {"status": "DENIED"})
    def test_assessment_ledger_verifies(self):
        self.add("e1", "SUPPORTS")
        self.store.assess(claim_id="claim-1", hypothesis_id="hyp-1", now=self.now)
        self.assertTrue(self.store.verify_assessment_ledger()["valid"])


if __name__ == "__main__":
    unittest.main()
