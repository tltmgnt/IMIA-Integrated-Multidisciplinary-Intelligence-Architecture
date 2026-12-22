"""Synthetic tests for LLM-assisted external authorization gateway."""
import unittest
from datetime import datetime, timezone
from imia.external_authorization_gateway_207 import (
    AuthorityRecord, ExternalAuthorizationDecision, create_llm_review_advisory,
    verify_external_authorization, make_gap_closure_verifier,
)
from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS

def h(s):
    import hashlib
    return hashlib.sha256(s.encode()).hexdigest()

class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.problem=OPEN_PROBLEM_IDS[0]
        self.pkg=h("package"); self.ev=h("evidence")
        self.authority=AuthorityRecord("authority-1","org-1","key-1","CERTIFICATION_AUTHORITY",
            ("RESEARCH_GAP_CLOSURE",),True,True,False)
        self.decision=ExternalAuthorizationDecision(
            "decision-1",self.problem,"gap-1",self.pkg,self.ev,"AUTHORIZE_GAP_CLOSURE",
            "authority-1","org-1","CERTIFICATION_AUTHORITY","RESEARCH_GAP_CLOSURE",
            "2026-12-22T10:00:00Z","2026-12-23T10:00:00Z","nonce-1","key-1",h("rationale"),"sig")
        self.kw=dict(expected_problem_id=self.problem,expected_gap_id="gap-1",
            expected_package_sha256=self.pkg,expected_evidence_sha256=self.ev,
            authority_lookup=lambda aid:self.authority,
            trusted_signature_verifier=lambda key,payload,sig: key=="key-1" and sig=="sig",
            consume_nonce=lambda aid,nonce:True,now_utc="2026-12-22T12:00:00Z")
    def test_valid_external_authorization(self):
        self.assertTrue(verify_external_authorization(self.decision,**self.kw).accepted)
    def test_llm_advisory_never_authorizes(self):
        a=create_llm_review_advisory(package_sha256=self.pkg,evidence_sha256=self.ev,
            recommendation="Request independent review",model_id="test-model")
        self.assertTrue(a.advisory_only); self.assertFalse(a.authorization_granted)
    def test_llm_cannot_set_authorization_granted(self):
        from dataclasses import replace
        a=create_llm_review_advisory(package_sha256=self.pkg,evidence_sha256=self.ev,
            recommendation="Review",model_id="test-model")
        with self.assertRaises(ValueError): replace(a,authorization_granted=True).validate()
    def test_package_mismatch_blocks(self):
        kw=dict(self.kw); kw["expected_package_sha256"]=h("other")
        self.assertFalse(verify_external_authorization(self.decision,**kw).accepted)
    def test_evidence_mismatch_blocks(self):
        kw=dict(self.kw); kw["expected_evidence_sha256"]=h("other")
        self.assertFalse(verify_external_authorization(self.decision,**kw).accepted)
    def test_problem_mismatch_blocks(self):
        kw=dict(self.kw); kw["expected_problem_id"]=OPEN_PROBLEM_IDS[1]
        self.assertFalse(verify_external_authorization(self.decision,**kw).accepted)
    def test_gap_mismatch_blocks(self):
        kw=dict(self.kw); kw["expected_gap_id"]="other"
        self.assertFalse(verify_external_authorization(self.decision,**kw).accepted)
    def test_invalid_signature_blocks(self):
        kw=dict(self.kw); kw["trusted_signature_verifier"]=lambda *a:False
        self.assertIn("SIGNATURE_INVALID",verify_external_authorization(self.decision,**kw).blockers)
    def test_unknown_authority_blocks(self):
        kw=dict(self.kw); kw["authority_lookup"]=lambda aid:None
        self.assertIn("AUTHORITY_NOT_REGISTERED",verify_external_authorization(self.decision,**kw).blockers)
    def test_wrong_organization_blocks(self):
        from dataclasses import replace
        kw=dict(self.kw); kw["authority_lookup"]=lambda aid:replace(self.authority,organization_id="other")
        self.assertFalse(verify_external_authorization(self.decision,**kw).accepted)
    def test_revoked_authority_blocks(self):
        from dataclasses import replace
        kw=dict(self.kw); kw["authority_lookup"]=lambda aid:replace(self.authority,revoked=True)
        self.assertFalse(verify_external_authorization(self.decision,**kw).accepted)
    def test_unqualified_authority_blocks(self):
        from dataclasses import replace
        kw=dict(self.kw); kw["authority_lookup"]=lambda aid:replace(self.authority,qualified=False)
        self.assertFalse(verify_external_authorization(self.decision,**kw).accepted)
    def test_wrong_role_blocks(self):
        from dataclasses import replace
        kw=dict(self.kw); kw["authority_lookup"]=lambda aid:replace(self.authority,role="OBSERVER")
        self.assertFalse(verify_external_authorization(self.decision,**kw).accepted)
    def test_wrong_scope_blocks(self):
        from dataclasses import replace
        kw=dict(self.kw); kw["authority_lookup"]=lambda aid:replace(self.authority,scopes=())
        self.assertFalse(verify_external_authorization(self.decision,**kw).accepted)
    def test_expired_authorization_blocks(self):
        kw=dict(self.kw); kw["now_utc"]="2026-12-24T00:00:00Z"
        self.assertIn("AUTHORIZATION_EXPIRED",verify_external_authorization(self.decision,**kw).blockers)
    def test_future_authorization_blocks(self):
        kw=dict(self.kw); kw["now_utc"]="2026-12-21T00:00:00Z"
        self.assertIn("AUTHORIZATION_NOT_YET_VALID",verify_external_authorization(self.decision,**kw).blockers)
    def test_replayed_nonce_blocks(self):
        kw=dict(self.kw); kw["consume_nonce"]=lambda *a:False
        self.assertIn("NONCE_REPLAYED_OR_UNAVAILABLE",verify_external_authorization(self.decision,**kw).blockers)
    def test_nonce_store_failure_blocks(self):
        def fail(*a): raise RuntimeError("offline")
        kw=dict(self.kw); kw["consume_nonce"]=fail
        self.assertIn("REPLAY_PROTECTION_UNAVAILABLE",verify_external_authorization(self.decision,**kw).blockers)
    def test_signature_service_failure_blocks(self):
        def fail(*a): raise RuntimeError("offline")
        kw=dict(self.kw); kw["trusted_signature_verifier"]=fail
        self.assertFalse(verify_external_authorization(self.decision,**kw).accepted)
    def test_reject_decision_cannot_close(self):
        from dataclasses import replace
        d=replace(self.decision,decision="REJECT")
        self.assertFalse(verify_external_authorization(d,**self.kw).accepted)
    def test_bad_digest_rejected(self):
        from dataclasses import replace
        d=replace(self.decision,package_sha256="bad")
        with self.assertRaises(ValueError): verify_external_authorization(d,**self.kw)
    def test_missing_timezone_rejected(self):
        from dataclasses import replace
        d=replace(self.decision,expires_at_utc="2026-12-23T10:00:00")
        with self.assertRaises(ValueError): verify_external_authorization(d,**self.kw)
    def test_callback_exact_digest_binding(self):
        digest=self.decision.decision_sha256
        cb=make_gap_closure_verifier({digest:self.decision},expected_problem_id=self.problem,
            expected_package_sha256=self.pkg,expected_evidence_sha256_by_gap={"gap-1":self.ev},
            authority_lookup=lambda aid:self.authority,
            trusted_signature_verifier=lambda *a:True,consume_nonce=lambda *a:True,
            now_utc="2026-12-22T12:00:00Z")
        self.assertTrue(cb("gap-1",digest)); self.assertFalse(cb("gap-1",h("wrong")))
    def test_callback_rejects_wrong_gap(self):
        digest=self.decision.decision_sha256
        cb=make_gap_closure_verifier({digest:self.decision},expected_problem_id=self.problem,
            expected_package_sha256=self.pkg,expected_evidence_sha256_by_gap={"gap-1":self.ev},
            authority_lookup=lambda aid:self.authority,trusted_signature_verifier=lambda *a:True,
            consume_nonce=lambda *a:True,now_utc="2026-12-22T12:00:00Z")
        self.assertFalse(cb("gap-other",digest))
    def test_authority_registry_failure_blocks(self):
        kw=dict(self.kw)
        def fail(aid): raise RuntimeError("registry offline")
        kw["authority_lookup"]=fail
        self.assertIn("AUTHORITY_REGISTRY_UNAVAILABLE",verify_external_authorization(self.decision,**kw).blockers)
    def test_callback_integrates_with_milestone_206(self):
        from imia.continuous_research_feedback_206 import ResearchGap, ResearchEvidence, evaluate_gap_feedback
        gap=ResearchGap("gap-1",self.problem,"PROOF_OBLIGATION","test obligation","obl-1",.8,.5,.5,.5,.8,.2)
        evidence=ResearchEvidence("ev-1","gap-1",self.problem,self.ev,"INDEPENDENTLY_VERIFIED","independent replay","reviewer","org")
        digest=self.decision.decision_sha256
        callback=make_gap_closure_verifier({digest:self.decision},expected_problem_id=self.problem,
            expected_package_sha256=self.pkg,expected_evidence_sha256_by_gap={"gap-1":self.ev},
            authority_lookup=lambda aid:self.authority,trusted_signature_verifier=lambda *a:True,
            consume_nonce=lambda *a:True,now_utc="2026-12-22T12:00:00Z")
        result=evaluate_gap_feedback((gap,),(evidence,),external_closure_authorizations={"gap-1":digest},
            external_closure_authorization_verifier=callback)
        self.assertEqual(result[0].resulting_state,"CLOSED_BY_EXTERNAL_AUTHORITY")
    def test_malformed_authority_record_blocks(self):
        kw=dict(self.kw); kw["authority_lookup"]=lambda aid:{"authority_id":aid}
        self.assertIn("AUTHORITY_REGISTRY_RECORD_INVALID",verify_external_authorization(self.decision,**kw).blockers)
    def test_invalid_binding_does_not_consume_nonce(self):
        consumed=[]
        kw=dict(self.kw); kw["expected_package_sha256"]=h("wrong")
        kw["consume_nonce"]=lambda *a:consumed.append(a) or True
        verify_external_authorization(self.decision,**kw)
        self.assertEqual(consumed,[])
    def test_proof_state_never_promoted(self):
        result=verify_external_authorization(self.decision,**self.kw)
        self.assertEqual(result.proof_validity,"NOT_VERIFIED")
        self.assertEqual(result.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(result.claim_state_mutated)

if __name__=="__main__": unittest.main()
