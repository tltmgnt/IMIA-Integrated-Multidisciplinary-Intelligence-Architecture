import unittest
from datetime import datetime, timezone
from imia.autonomous_scientific_knowledge_revalidation import (
    AutonomousScientificKnowledgeRevalidator, KnowledgeRevalidationError, _digest
)

NOW = "2026-12-22T12:00:00Z"
class RevalidationTests(unittest.TestCase):
    def setUp(self):
        self.engine = AutonomousScientificKnowledgeRevalidator()
        self.m40 = {"schema":"imia.autonomous-scientific-result-adjudication/1.0",
          "adjudication_id":"adj-1","decision":"SUPPORT",
          "tect_x_transition":{"to":"SUPPORTED","authorized":True},
          "upstream":{"m39_report_id":"m39-1","m39_package_digest":"a"*64,
            "m38_execution_report_id":"m38-1","m38_execution_report_digest":"b"*64}}
        self.engine.register_supported_claim(m40_adjudication=self.m40, claim_id="A",
          proposition="A is supported", accepted_at=NOW)
        self.engine.register_supported_claim(m40_adjudication=self.m40, claim_id="B",
          proposition="B depends on A", dependencies=["A"], accepted_at=NOW)
    def tearDown(self): self.engine.close()
    def event(self, status="UNVERIFIED"):
        return self.engine.submit_evidence_event(claim_id="A", evidence_id="e-1",
          evidence_digest="c"*64, source_ref="artifact://e-1", event_type="CONTRADICTS",
          verification_status=status, provenance="independent study", occurred_at=NOW,
          reviewer_id="reviewer" if status=="VERIFIED_BY_AUTHORITY" else None,
          verification_attestation="attested" if status=="VERIFIED_BY_AUTHORITY" else None)
    def test_register_supported_claim(self):
        self.assertEqual(self.engine.get_claim("A")["status"], "SUPPORTED")
    def test_m40_support_required(self):
        bad=dict(self.m40, decision="REJECT")
        with self.assertRaises(KnowledgeRevalidationError):
            self.engine.register_supported_claim(m40_adjudication=bad, claim_id="X", proposition="x", accepted_at=NOW)
    def test_authorized_supported_transition_required(self):
        bad=dict(self.m40, tect_x_transition={"to":"REJECTED","authorized":True})
        with self.assertRaises(KnowledgeRevalidationError):
            self.engine.register_supported_claim(m40_adjudication=bad, claim_id="X", proposition="x", accepted_at=NOW)
    def test_m39_digest_required(self):
        bad=dict(self.m40, upstream=dict(self.m40["upstream"], m39_package_digest="bad"))
        with self.assertRaises(KnowledgeRevalidationError):
            self.engine.register_supported_claim(m40_adjudication=bad, claim_id="X", proposition="x", accepted_at=NOW)
    def test_duplicate_claim_rejected(self):
        with self.assertRaises(KnowledgeRevalidationError):
            self.engine.register_supported_claim(m40_adjudication=self.m40, claim_id="A", proposition="again", accepted_at=NOW)
    def test_unverified_evidence_does_not_reject_claim(self):
        e=self.event()
        self.assertEqual(e["decision"], "UNVERIFIED_EVIDENCE_RECORDED_ONLY")
        self.assertEqual(self.engine.get_claim("A")["status"], "REVIEW_REQUIRED_UNVERIFIED_EVIDENCE")
    def test_verified_evidence_requests_revalidation(self):
        e=self.event("VERIFIED_BY_AUTHORITY")
        self.assertEqual(e["decision"], "REVALIDATION_REQUIRED")
        self.assertEqual(self.engine.get_claim("A")["status"], "REVALIDATION_REQUIRED")
    def test_explicit_dependents_flagged(self):
        self.event()
        self.assertEqual(self.engine.get_claim("B")["status"], "DEPENDENCY_REVALIDATION_REQUIRED")
    def test_unverified_evidence_flags_dependents_without_rejecting(self):
        self.event()
        self.assertNotEqual(self.engine.get_claim("B")["status"], "REJECTED")
    def test_bad_digest_rejected(self):
        with self.assertRaises(KnowledgeRevalidationError):
            self.engine.submit_evidence_event(claim_id="A", evidence_id="e", evidence_digest="bad",
              source_ref="ref", event_type="CONTRADICTS", verification_status="UNVERIFIED",
              provenance="source", occurred_at=NOW)
    def test_unknown_event_type_rejected(self):
        with self.assertRaises(KnowledgeRevalidationError):
            self.engine.submit_evidence_event(claim_id="A", evidence_id="e", evidence_digest="c"*64,
              source_ref="ref", event_type="MAGIC", verification_status="UNVERIFIED",
              provenance="source", occurred_at=NOW)
    def test_only_explicit_dependencies_propagate(self):
        self.engine.register_supported_claim(m40_adjudication=self.m40, claim_id="C",
          proposition="unrelated", dependencies=[], accepted_at=NOW)
        self.event()
        self.assertEqual(self.engine.get_claim("C")["status"], "SUPPORTED")
    def test_stale_digest_blocks_resolution(self):
        self.event()
        with self.assertRaises(KnowledgeRevalidationError):
            self.resolve(expected="0"*64)
    def reviews(self, digest, resolution):
        return [{"reviewer_id":f"r{i}","claim_digest":digest,"resolution":resolution,
          "rationale":"reviewed evidence","attestation":"signed statement","reviewed_at":NOW} for i in (1,2)]
    def authority(self, digest, resolution):
        return {"authority_id":"chair","authorized":True,"claim_digest":digest,
          "resolution":resolution,"authorization_basis":"delegated authority",
          "attestation":"approved","approved_at":NOW,"reason":"evidence invalidates proposition"}
    def resolve(self, expected=None, resolution="REAFFIRM", replacement=None):
        h=self.engine.get_claim("A")
        return self.engine.resolve_revalidation(claim_id="A", expected_claim_digest=expected or h["current_digest"],
          resolution=resolution, reviewer_decisions=self.reviews(h["current_digest"], resolution),
          authority=self.authority(h["current_digest"], resolution), reviewed_at=NOW,
          replacement_proposition=replacement)
    def test_reaffirm_creates_new_revision(self):
        self.event("VERIFIED_BY_AUTHORITY")
        r=self.resolve()
        self.assertEqual(r["revision"], 2)
        self.assertEqual(r["status"], "SUPPORTED")
        self.assertEqual(len(self.engine.claim_history("A")), 2)
    def test_supersede_preserves_old_revision(self):
        self.event("VERIFIED_BY_AUTHORITY")
        r=self.resolve(resolution="SUPERSEDE", replacement="A revised proposition")
        self.assertEqual(r["status"], "SUPERSEDED")
        self.assertEqual(self.engine.claim_history("A")[0]["proposition"], "A is supported")
    def test_withdraw_requires_reason(self):
        self.event("VERIFIED_BY_AUTHORITY")
        authority=self.authority(self.engine.get_claim("A")["current_digest"], "WITHDRAW")
        authority.pop("reason")
        h=self.engine.get_claim("A")
        with self.assertRaises(KnowledgeRevalidationError):
            self.engine.resolve_revalidation(claim_id="A", expected_claim_digest=h["current_digest"],
              resolution="WITHDRAW", reviewer_decisions=self.reviews(h["current_digest"], "WITHDRAW"),
              authority=authority, reviewed_at=NOW)
    def test_reviewer_disagreement_blocks_resolution(self):
        self.event("VERIFIED_BY_AUTHORITY")
        h=self.engine.get_claim("A"); reviews=self.reviews(h["current_digest"], "REAFFIRM")
        reviews[1]["resolution"]="WITHDRAW"
        with self.assertRaises(KnowledgeRevalidationError):
            self.engine.resolve_revalidation(claim_id="A", expected_claim_digest=h["current_digest"],
              resolution="REAFFIRM", reviewer_decisions=reviews,
              authority=self.authority(h["current_digest"], "REAFFIRM"), reviewed_at=NOW)
    def test_authority_must_be_separate(self):
        self.event("VERIFIED_BY_AUTHORITY")
        h=self.engine.get_claim("A"); authority=self.authority(h["current_digest"], "REAFFIRM")
        authority["authority_id"]="r1"
        with self.assertRaises(KnowledgeRevalidationError):
            self.engine.resolve_revalidation(claim_id="A", expected_claim_digest=h["current_digest"],
              resolution="REAFFIRM", reviewer_decisions=self.reviews(h["current_digest"], "REAFFIRM"),
              authority=authority, reviewed_at=NOW)
    def test_append_only_event_ledger(self):
        self.event()
        self.assertTrue(self.engine.verify_ledger()["valid"])
        with self.assertRaises(Exception):
            self.engine.db.execute("DELETE FROM revalidation_events")
    def test_history_is_append_only(self):
        with self.assertRaises(Exception):
            self.engine.db.execute("DELETE FROM claims")
    def test_malformed_time_rejected(self):
        with self.assertRaises(KnowledgeRevalidationError):
            self.engine.register_supported_claim(m40_adjudication=self.m40, claim_id="X", proposition="x", accepted_at="yesterday")

if __name__ == "__main__": unittest.main()
