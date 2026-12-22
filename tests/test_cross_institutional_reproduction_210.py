"""Synthetic tests for cross-institutional reproduction evidence."""
import unittest
from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS
from imia.cross_institutional_reproduction_210 import (
 ReproductionPackage,ReproductionAttestation,evaluate_reproduction,
 assess_six_problem_portfolio,validate_reproduction_report,validate_six_problem_portfolio)

def sha(s): return __import__("hashlib").sha256(s.encode()).hexdigest()
def package(problem=OPEN_PROBLEM_IDS[0]):
 return ReproductionPackage("pkg-1",problem,"stmt-1",1,sha("statement"),"cand-1",
  sha("source"),sha("project"),sha("toolchain"),sha("environment"),sha("result"))
def att(pkg,org,runner,env,outcome="REPRODUCED",aid=None):
 return ReproductionAttestation(aid or "att-"+org,pkg.package_sha256,pkg.problem_id,
  pkg.statement_sha256,pkg.source_sha256,pkg.project_manifest_sha256,pkg.toolchain_manifest_sha256,
  pkg.environment_manifest_sha256,sha("result"),outcome,org,"reviewer-"+org,runner,env,
  "2026-12-22T10:00:00Z","nonce-"+org,"key-"+org,"signed")
def nonce_store():
 seen=set()
 def consume(authority,nonce):
  key=(authority,nonce)
  if key in seen: return False
  seen.add(key); return True
 return consume
def evaluate(rows,p=None):
 return evaluate_reproduction(p or package(),rows,trusted_signature_verifier=lambda k,m,s:True,
  reviewer_authorizer=lambda reviewer,org,scope:True,now_utc="2026-12-22T11:00:00Z",consume_nonce=nonce_store())
class Reproduction210Tests(unittest.TestCase):
 def test_two_orgs_reproduced(self):
  p=package(); r=evaluate([att(p,"org-a","run-a","env-a"),att(p,"org-b","run-b","env-b")],p)
  self.assertTrue(r.decision.startswith("INDEPENDENT_REPRODUCTION_RECORDED"))
 def test_same_org_not_independent(self):
  p=package(); r=evaluate([att(p,"org-a","run-a","env-a"),att(p,"org-a","run-b","env-b","REPRODUCED","att-2")],p)
  self.assertIn("INSUFFICIENT_AUTHENTICATED_INDEPENDENT_ORGANIZATIONS",r.blockers)
 def test_one_runner_blocks(self):
  p=package(); r=evaluate([att(p,"org-a","run-a","env-a"),att(p,"org-b","run-a","env-b")],p)
  self.assertIn("INSUFFICIENT_DISTINCT_RUNNERS",r.blockers)
 def test_one_environment_blocks(self):
  p=package(); r=evaluate([att(p,"org-a","run-a","env-a"),att(p,"org-b","run-b","env-a")],p)
  self.assertIn("INSUFFICIENT_DISTINCT_ENVIRONMENTS",r.blockers)
 def test_disagreement_blocks(self):
  p=package(); r=evaluate([att(p,"org-a","run-a","env-a"),att(p,"org-b","run-b","env-b","NOT_REPRODUCED")],p)
  self.assertIn("CROSS_INSTITUTION_REPRODUCTION_DISAGREEMENT",r.blockers)
 def test_inconclusive_blocks(self):
  p=package(); r=evaluate([att(p,"org-a","run-a","env-a"),att(p,"org-b","run-b","env-b","INCONCLUSIVE")],p)
  self.assertIn("INCONCLUSIVE_REPRODUCTION_EVIDENCE",r.blockers)
 def test_invalid_signature_rejected(self):
  p=package(); r=evaluate_reproduction(p,[att(p,"org-a","run-a","env-a")],trusted_signature_verifier=lambda *x:False,reviewer_authorizer=lambda *x:True,now_utc="2026-12-22T11:00:00Z",consume_nonce=nonce_store())
  self.assertFalse(r.assessments[0].accepted)
 def test_reviewer_not_authorized(self):
  p=package(); r=evaluate_reproduction(p,[att(p,"org-a","run-a","env-a")],trusted_signature_verifier=lambda *x:True,reviewer_authorizer=lambda *x:False,now_utc="2026-12-22T11:00:00Z",consume_nonce=nonce_store())
  self.assertIn("REVIEWER_NOT_AUTHORIZED",r.assessments[0].blockers)
 def test_nonce_replay_blocks(self):
  p=package(); r=evaluate_reproduction(p,[att(p,"org-a","run-a","env-a")],trusted_signature_verifier=lambda *x:True,reviewer_authorizer=lambda *x:True,consume_nonce=lambda *x:False,now_utc="2026-12-22T11:00:00Z",consume_nonce=nonce_store())
  self.assertIn("NONCE_REPLAYED_OR_UNAVAILABLE",r.assessments[0].blockers)
 def test_wrong_package_binding(self):
  p=package(); row=att(p,"org-a","run-a","env-a")
  from dataclasses import replace
  r=evaluate_reproduction(p,[replace(row,package_sha256=sha("other"))],trusted_signature_verifier=lambda *x:True,reviewer_authorizer=lambda *x:True,now_utc="2026-12-22T11:00:00Z",consume_nonce=nonce_store())
  self.assertIn("BINDING_MISMATCH:package_sha256",r.assessments[0].blockers)
 def test_wrong_source_binding(self):
  p=package(); from dataclasses import replace
  r=evaluate_reproduction(p,[replace(att(p,"org-a","run-a","env-a"),source_sha256=sha("other"))],trusted_signature_verifier=lambda *x:True,reviewer_authorizer=lambda *x:True,now_utc="2026-12-22T11:00:00Z",consume_nonce=nonce_store())
  self.assertIn("BINDING_MISMATCH:source_sha256",r.assessments[0].blockers)
 def test_future_attestation_rejected(self):
  p=package(); from dataclasses import replace
  r=evaluate_reproduction(p,[replace(att(p,"org-a","run-a","env-a"),issued_at_utc="2027-01-01T00:00:00Z")],trusted_signature_verifier=lambda *x:True,reviewer_authorizer=lambda *x:True,now_utc="2026-12-22T11:00:00Z",consume_nonce=nonce_store())
  self.assertIn("ATTESTATION_NOT_YET_VALID",r.assessments[0].blockers)
 def test_duplicate_attestation_id_rejected(self):
  p=package()
  with self.assertRaises(ValueError): evaluate([att(p,"org-a","run-a","env-a"),att(p,"org-b","run-b","env-b",aid="att-org-a")],p)
 def test_report_digest_validation(self):
  p=package(); r=evaluate([att(p,"org-a","run-a","env-a")],p)
  self.assertTrue(validate_reproduction_report(r))
 def test_report_tamper_rejected(self):
  from dataclasses import replace
  p=package(); r=evaluate([att(p,"org-a","run-a","env-a")],p)
  with self.assertRaises(ValueError): validate_reproduction_report(replace(r,decision="ACCEPTED"))
 def test_package_digest_stable(self):
  self.assertEqual(package().package_sha256,package().package_sha256)
 def test_package_rejects_unknown_problem(self):
  with self.assertRaises(ValueError): package("poincare-conjecture").validate()
 def test_package_rejects_bad_digest(self):
  from dataclasses import replace
  with self.assertRaises(ValueError): replace(package(),source_sha256="bad").validate()
 def test_zero_minimum_rejected(self):
  p=package()
  with self.assertRaises(ValueError): evaluate_reproduction(p,[],trusted_signature_verifier=lambda *x:True,reviewer_authorizer=lambda *x:True,now_utc="2026-12-22T11:00:00Z",minimum_independent_organizations=1)
 def test_empty_evidence_blocks(self):
  p=package(); r=evaluate([],p)
  self.assertEqual(r.decision,"REPRODUCTION_DISPUTED_OR_INCOMPLETE")
 def test_six_problem_portfolio_reports_missing(self):
  p=package(); r=evaluate([att(p,"org-a","run-a","env-a")],p)
  portfolio=assess_six_problem_portfolio([r])
  self.assertEqual(len(portfolio.missing_problem_ids),5)
 def test_six_problem_portfolio_duplicate_rejected(self):
  p=package(); r=evaluate([att(p,"org-a","run-a","env-a")],p)
  with self.assertRaises(ValueError): assess_six_problem_portfolio([r,r])
 def test_portfolio_validation(self):
  p=package(); r=evaluate([att(p,"org-a","run-a","env-a")],p)
  self.assertTrue(validate_six_problem_portfolio(assess_six_problem_portfolio([r])))
 def test_wrong_observed_result_digest_blocks(self):
  p=package(); from dataclasses import replace
  row=replace(att(p,"org-a","run-a","env-a"),observed_result_sha256=sha("different"))
  r=evaluate_reproduction(p,[row],trusted_signature_verifier=lambda *x:True,reviewer_authorizer=lambda *x:True,now_utc="2026-12-22T11:00:00Z",consume_nonce=nonce_store())
  self.assertIn("OBSERVED_RESULT_DIGEST_MISMATCH",r.assessments[0].blockers)
 def test_invalid_attestation_does_not_consume_nonce(self):
  p=package(); consumed=[]
  r=evaluate_reproduction(p,[att(p,"org-a","run-a","env-a")],trusted_signature_verifier=lambda *x:False,
    reviewer_authorizer=lambda *x:True,consume_nonce=lambda *x:consumed.append(x) or True,now_utc="2026-12-22T11:00:00Z",consume_nonce=nonce_store())
  self.assertFalse(r.assessments[0].accepted); self.assertEqual(consumed,[])
 def test_proof_invariants(self):
  p=package(); r=evaluate([att(p,"org-a","run-a","env-a")],p)
  self.assertEqual(r.proof_validity,"NOT_VERIFIED")
  self.assertEqual(r.theorem_resolution,"NOT_ASSESSED")
  self.assertFalse(r.claim_state_mutated)
if __name__=="__main__": unittest.main()
