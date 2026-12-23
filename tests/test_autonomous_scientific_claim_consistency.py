import unittest
from imia.autonomous_scientific_claim_consistency import (
    AutonomousScientificClaimConsistency, ClaimConsistencyError
)
NOW="2026-12-22T12:00:00Z"
def claim(cid, proposition, deps=None):
    return {"schema":"imia.supported-scientific-claim/1.0","claim_id":cid,
      "revision":1,"proposition":proposition,"dependencies":deps or [],
      "status":"SUPPORTED","accepted_at":NOW}
class ConsistencyTests(unittest.TestCase):
    def setUp(self):
        self.engine=AutonomousScientificClaimConsistency()
        for c in [claim("A","A is true"),claim("B","B is false"),claim("C","C depends on A",["A"]),
                  claim("D","D depends on C",["C"])]:
            self.engine.register_supported_claim(c)
    def tearDown(self): self.engine.close()
    def candidate(self, **kwargs):
        args=dict(claim_a="A",claim_b="B",conflict_type="DIRECT_CONTRADICTION",
          scope="same domain and conditions",rationale="The propositions appear incompatible.",
          evidence_refs=["paper://evidence-1"],submitted_by="analyst",submitted_at=NOW,
          assessment="EVIDENCE_ATTACHED")
        args.update(kwargs)
        return self.engine.submit_conflict_candidate(**args)
    def test_register_supported_claim(self):
        self.assertTrue(self.engine.register_supported_claim(claim("E","E"))["registered"])
    def test_reject_non_m41_schema(self):
        with self.assertRaises(ClaimConsistencyError): self.engine.register_supported_claim({"claim_id":"x"})
    def test_reject_non_supported_claim(self):
        c=claim("E","E"); c["status"]="UNDER_REVIEW"
        with self.assertRaises(ClaimConsistencyError): self.engine.register_supported_claim(c)
    def test_duplicate_claim_different_content_rejected(self):
        with self.assertRaises(ClaimConsistencyError): self.engine.register_supported_claim(claim("A","changed"))
    def test_unknown_claim_rejected(self):
        with self.assertRaises(ClaimConsistencyError): self.candidate(claim_a="missing")
    def test_self_conflict_rejected(self):
        with self.assertRaises(ClaimConsistencyError): self.candidate(claim_b="A")
    def test_invalid_conflict_type_rejected(self):
        with self.assertRaises(ClaimConsistencyError): self.candidate(conflict_type="GUESS")
    def test_evidence_refs_required_for_attached(self):
        with self.assertRaises(ClaimConsistencyError): self.candidate(evidence_refs=[])
    def test_unverified_candidate_can_be_recorded(self):
        c=self.candidate(assessment="UNVERIFIED",evidence_refs=[])
        self.assertEqual(c["status"],"OPEN_FOR_REVIEW")
    def test_candidate_does_not_reject_claims(self):
        self.candidate()
        self.assertEqual(self.engine._claim("A")[0]["status"],"SUPPORTED")
        self.assertEqual(self.engine._claim("B")[0]["status"],"SUPPORTED")
    def test_dependency_impact_transitive(self):
        c=self.candidate()
        self.assertEqual(c["affected_dependent_claim_ids"],["C","D"])
    def test_no_inferred_dependencies(self):
        self.engine.register_supported_claim(claim("E","unrelated"))
        c=self.candidate()
        self.assertNotIn("E",c["affected_dependent_claim_ids"])
    def test_unknown_conflict_type_case_sensitive(self):
        with self.assertRaises(ClaimConsistencyError): self.candidate(conflict_type="direct_contradiction")
    def test_stale_digest_rejected(self):
        c=self.candidate()
        with self.assertRaises(ClaimConsistencyError):
            self.adjudicate(c,expected="0"*64)
    def reviews(self,c,res):
        return [{"reviewer_id":f"r{i}","conflict_digest":c["conflict_digest"],
          "resolution":res,"rationale":"Reviewed propositions and evidence.",
          "attestation":"reviewer attests","reviewed_at":NOW} for i in (1,2)]
    def authority(self,c,res):
        return {"authority_id":"chair","authorized":True,"conflict_digest":c["conflict_digest"],
          "resolution":res,"authorization_basis":"delegated governance authority",
          "attestation":"authorized decision","approved_at":NOW}
    def adjudicate(self,c,expected=None,res="CONFIRM_CONFLICT"):
        return self.engine.adjudicate_conflict(conflict_id=c["conflict_id"],
          expected_conflict_digest=expected or c["conflict_digest"],resolution=res,
          reviewer_decisions=self.reviews(c,res),authority=self.authority(c,res),adjudicated_at=NOW)
    def test_confirm_conflict_requires_revalidation_not_auto_reject(self):
        c=self.candidate(); out=self.adjudicate(c)
        self.assertEqual(out["status"],"CONFIRMED_CONFLICT_REQUIRES_CLAIM_REVALIDATION")
        self.assertFalse(out["claim_mutation"])
        self.assertEqual(self.engine._claim("A")[0]["status"],"SUPPORTED")
    def test_no_conflict_resolution(self):
        c=self.candidate(); self.assertEqual(self.adjudicate(c,res="NO_CONFLICT")["status"],"CLOSED_NO_CONFLICT")
    def test_scoped_coexistence_resolution(self):
        c=self.candidate()
        out=self.engine.adjudicate_conflict(conflict_id=c["conflict_id"],expected_conflict_digest=c["conflict_digest"],
          resolution="COEXIST_WITH_SCOPE",reviewer_decisions=self.reviews(c,"COEXIST_WITH_SCOPE"),
          authority=self.authority(c,"COEXIST_WITH_SCOPE"),adjudicated_at=NOW,scope_note="Different boundary conditions.")
        self.assertEqual(out["status"],"CLOSED_SCOPED")
    def test_escalation_resolution(self):
        c=self.candidate(); self.assertEqual(self.adjudicate(c,res="ESCALATE_FOR_FORMAL_REVIEW")["status"],"ESCALATED")
    def test_reviewer_disagreement_rejected(self):
        c=self.candidate(); reviews=self.reviews(c,"NO_CONFLICT"); reviews[1]["resolution"]="CONFIRM_CONFLICT"
        with self.assertRaises(ClaimConsistencyError):
            self.engine.adjudicate_conflict(conflict_id=c["conflict_id"],expected_conflict_digest=c["conflict_digest"],
              resolution="NO_CONFLICT",reviewer_decisions=reviews,authority=self.authority(c,"NO_CONFLICT"),adjudicated_at=NOW)
    def test_duplicate_reviewers_rejected(self):
        c=self.candidate(); reviews=self.reviews(c,"NO_CONFLICT"); reviews[1]["reviewer_id"]="r1"
        with self.assertRaises(ClaimConsistencyError):
            self.engine.adjudicate_conflict(conflict_id=c["conflict_id"],expected_conflict_digest=c["conflict_digest"],
              resolution="NO_CONFLICT",reviewer_decisions=reviews,authority=self.authority(c,"NO_CONFLICT"),adjudicated_at=NOW)
    def test_authority_must_be_separate(self):
        c=self.candidate(); auth=self.authority(c,"NO_CONFLICT"); auth["authority_id"]="r1"
        with self.assertRaises(ClaimConsistencyError):
            self.engine.adjudicate_conflict(conflict_id=c["conflict_id"],expected_conflict_digest=c["conflict_digest"],
              resolution="NO_CONFLICT",reviewer_decisions=self.reviews(c,"NO_CONFLICT"),authority=auth,adjudicated_at=NOW)
    def test_authority_digest_binding(self):
        c=self.candidate(); auth=self.authority(c,"NO_CONFLICT"); auth["conflict_digest"]="f"*64
        with self.assertRaises(ClaimConsistencyError):
            self.engine.adjudicate_conflict(conflict_id=c["conflict_id"],expected_conflict_digest=c["conflict_digest"],
              resolution="NO_CONFLICT",reviewer_decisions=self.reviews(c,"NO_CONFLICT"),authority=auth,adjudicated_at=NOW)
    def test_second_adjudication_rejected(self):
        c=self.candidate(); self.adjudicate(c,res="NO_CONFLICT")
        with self.assertRaises(ClaimConsistencyError): self.adjudicate(c,res="NO_CONFLICT")
    def test_hash_ledger_verifies(self):
        self.candidate()
        self.assertTrue(self.engine.verify_event_ledger()["valid"])
    def test_history_is_append_only(self):
        self.candidate()
        with self.assertRaises(Exception): self.engine.db.execute("DELETE FROM conflicts")
    def test_naive_timestamp_rejected(self):
        with self.assertRaises(ClaimConsistencyError): self.candidate(submitted_at="2026-12-22T12:00:00")

if __name__=="__main__": unittest.main()
