"""Synthetic tests for Milestone 205 certification handoff."""
import hashlib
import unittest
from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS
from imia.final_external_certification_handoff_205 import (
    CertificationGateReceipt, ExternalCertificationDecision,
    build_certification_handoff, apply_external_certification_decision,
    validate_certification_handoff_report, build_six_problem_certification_portfolio,
    _REQUIRED_GATES,
)

def sha(s): return hashlib.sha256(s.encode()).hexdigest()

class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.problem=OPEN_PROBLEM_IDS[0]
        self.package=sha("package")
        self.receipts=tuple(CertificationGateReceipt(g,"PASS",self.package,sha(g+" evidence"),sha(g+" report"),"assessor-"+g,"org-"+g) for g in _REQUIRED_GATES)
        self.verify=lambda key,payload,sig: sig=="valid"
    def test_all_gates_ready(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts)
        self.assertEqual(r.status,"READY_FOR_EXTERNAL_CERTIFICATION")
        self.assertTrue(validate_certification_handoff_report(r))
    def test_missing_gates_block(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts[:-1])
        self.assertEqual(r.status,"BLOCKED")
        self.assertIn("INDEPENDENT_AUDIT",r.missing_gate_ids)
    def test_explicit_missing_state_blocks(self):
        rows=self.receipts[:-1]+(CertificationGateReceipt(_REQUIRED_GATES[-1],"MISSING",self.package,sha("x"),sha("y"),"a","o"),)
        self.assertEqual(build_certification_handoff(self.problem,self.package,rows).status,"BLOCKED")
    def test_failed_gate_rejects(self):
        rows=self.receipts[:-1]+(CertificationGateReceipt(_REQUIRED_GATES[-1],"FAIL",self.package,sha("x"),sha("y"),"a","o"),)
        self.assertEqual(build_certification_handoff(self.problem,self.package,rows).status,"REJECTED")
    def test_inconclusive_gate_stays_inconclusive(self):
        rows=self.receipts[:-1]+(CertificationGateReceipt(_REQUIRED_GATES[-1],"INCONCLUSIVE",self.package,sha("x"),sha("y"),"a","o"),)
        self.assertEqual(build_certification_handoff(self.problem,self.package,rows).status,"INCONCLUSIVE")
    def test_package_mismatch_rejected(self):
        bad=self.receipts[0]
        with self.assertRaises(ValueError): build_certification_handoff(self.problem,sha("other"),(bad,))
    def test_duplicate_gate_rejected(self):
        with self.assertRaises(ValueError): build_certification_handoff(self.problem,self.package,(self.receipts[0],self.receipts[0]))
    def test_unknown_problem_rejected(self):
        with self.assertRaises(ValueError): build_certification_handoff("not-a-problem",self.package,self.receipts)
    def test_unknown_gate_rejected(self):
        bad=CertificationGateReceipt("FAKE","PASS",self.package,sha("e"),sha("r"),"a","o")
        with self.assertRaises(ValueError): build_certification_handoff(self.problem,self.package,(bad,))
    def test_invalid_digest_rejected(self):
        bad=CertificationGateReceipt(_REQUIRED_GATES[0],"PASS",self.package,"bad",sha("r"),"a","o")
        with self.assertRaises(ValueError): build_certification_handoff(self.problem,self.package,(bad,))
    def test_external_decision_requires_ready_report(self):
        r=build_certification_handoff(self.problem,self.package,())
        d=ExternalCertificationDecision("d",self.problem,self.package,r.report_sha256,"ACCEPT",sha("why"),"authority","org","key","nonce","valid")
        with self.assertRaises(ValueError): apply_external_certification_decision(r,d,trusted_signature_verifier=self.verify)
    def test_external_acceptance_requires_verified_signature(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts)
        d=ExternalCertificationDecision("d",self.problem,self.package,r.report_sha256,"ACCEPT",sha("why"),"authority","org","key","nonce","bad")
        with self.assertRaises(ValueError): apply_external_certification_decision(r,d,trusted_signature_verifier=self.verify)
    def test_external_acceptance_does_not_promote_proof(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts)
        d=ExternalCertificationDecision("d",self.problem,self.package,r.report_sha256,"ACCEPT",sha("why"),"authority","org","key","nonce","valid")
        out=apply_external_certification_decision(r,d,trusted_signature_verifier=self.verify)
        self.assertEqual(out.status,"EXTERNAL_DECISION_ACCEPTED_REQUIRES_PROOF_STATE_AUTHORITY")
        self.assertEqual(out.proof_validity,"NOT_VERIFIED")
    def test_external_rejection(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts)
        d=ExternalCertificationDecision("d",self.problem,self.package,r.report_sha256,"REJECT",sha("why"),"authority","org","key","nonce","valid")
        self.assertEqual(apply_external_certification_decision(r,d,trusted_signature_verifier=self.verify).status,"REJECTED")
    def test_external_inconclusive(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts)
        d=ExternalCertificationDecision("d",self.problem,self.package,r.report_sha256,"INCONCLUSIVE",sha("why"),"authority","org","key","nonce","valid")
        self.assertEqual(apply_external_certification_decision(r,d,trusted_signature_verifier=self.verify).status,"INCONCLUSIVE")
    def test_external_decision_report_validates(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts)
        d=ExternalCertificationDecision("d",self.problem,self.package,r.report_sha256,"REJECT",sha("why"),"authority","org","key","nonce","valid")
        self.assertTrue(validate_certification_handoff_report(apply_external_certification_decision(r,d,trusted_signature_verifier=self.verify)))
    def test_wrong_report_binding_rejected(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts)
        d=ExternalCertificationDecision("d",self.problem,self.package,sha("wrong"),"ACCEPT",sha("why"),"authority","org","key","nonce","valid")
        with self.assertRaises(ValueError): apply_external_certification_decision(r,d,trusted_signature_verifier=self.verify)
    def test_missing_verifier_rejected(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts)
        d=ExternalCertificationDecision("d",self.problem,self.package,r.report_sha256,"ACCEPT",sha("why"),"authority","org","key","nonce","valid")
        with self.assertRaises(ValueError): apply_external_certification_decision(r,d)
    def test_verifier_exception_rejected(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts)
        d=ExternalCertificationDecision("d",self.problem,self.package,r.report_sha256,"ACCEPT",sha("why"),"authority","org","key","nonce","valid")
        with self.assertRaises(ValueError): apply_external_certification_decision(r,d,trusted_signature_verifier=lambda *a:1/0)
    def test_tampered_report_rejected(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts)
        from dataclasses import replace
        with self.assertRaises(ValueError): validate_certification_handoff_report(replace(r,missing_gate_ids=("FAKE",)))
    def test_six_problem_missing_dossiers_block(self):
        p=build_six_problem_certification_portfolio({})
        self.assertEqual(p["blocked_count"],6)
    def test_six_problem_canonical_order(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts)
        p=build_six_problem_certification_portfolio({self.problem:r})
        self.assertEqual(tuple(x[0] for x in p["problem_reports"]),OPEN_PROBLEM_IDS)
        self.assertEqual(p["blocked_count"],5)
    def test_portfolio_rejects_key_mismatch(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts)
        with self.assertRaises(ValueError): build_six_problem_certification_portfolio({OPEN_PROBLEM_IDS[1]:r})
    def test_proof_state_invariants(self):
        r=build_certification_handoff(self.problem,self.package,self.receipts)
        self.assertEqual(r.proof_validity,"NOT_VERIFIED")
        self.assertEqual(r.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(r.claim_state_mutated)

if __name__=="__main__": unittest.main()
