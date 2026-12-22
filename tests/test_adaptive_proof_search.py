import hashlib,json,unittest
from types import SimpleNamespace
from unittest.mock import patch
from imia.adaptive_proof_search import (
 create_formalization_task,execute_adaptive_proof_search,validate_adaptive_proof_execution
)
SHA="a"*64
def digest(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def fixture(status="LEAN_ACCEPTED"):
 binding=SimpleNamespace(problem_id="riemann-hypothesis",statement_id="stmt-1",statement_version=2,statement_sha256="b"*64,source_sha256=SHA)
 discovery=SimpleNamespace(candidate_id="candidate-1",binding=binding)
 recommendation=SimpleNamespace(strategy_id="strategy-1",status="PROMISING")
 adaptation=SimpleNamespace(selected_strategy_id="strategy-1",recommendations=(recommendation,))
 spec={"schema":"imia.reviewed-lean-specification.v1","specification_id":"spec-1","target_claim_id":"claim-1","theorem_name":"Candidate.lemma","source_path":"Candidate.lean","source_sha256":SHA,"proposition":"Reviewed proposition","reviewer":"reviewer-1","reviewed_at":"2026-12-22T00:00:00Z","review_attestation":"I reviewed the proposition and source correspondence."}
 task=create_formalization_task(task_id="task-1",strategy_id="strategy-1",candidate_id="candidate-1",problem_id="riemann-hypothesis",statement_id="stmt-1",statement_version=2,statement_sha256="b"*64,source_sha256=SHA,source_path="Candidate.lean",project_dir="formal/lean",reviewed_specification=spec)
 payload={"schema":"imia.g6.candidate-execution.v1","candidate_id":"candidate-1","specification_id":"spec-1","target_claim_id":"claim-1","theorem_name":"Candidate.lemma","proposition":"Reviewed proposition","source_path":"Candidate.lean","source_sha256":SHA,"status":status,"return_code":0 if status=="LEAN_ACCEPTED" else 1,"tool_output":{"stdout":"","stderr":"","axiom_report_line":"does not depend on any axioms"},"reviewer":"reviewer-1","reviewed_at":"2026-12-22T00:00:00Z","review_attestation":"Reviewed source correspondence","execution_recorded_at":"2026-12-22T00:00:00Z","proof_registry_mutated":False,"claim_promoted":False,"proof_validity":"NOT_ASSESSED","millennium_problem_solved":False,"limitations":[]}
 record={"payload":payload,"sha256":digest(payload)}
 return discovery,adaptation,task,record

class AdaptiveProofSearchTests(unittest.TestCase):
 @patch("imia.adaptive_proof_search.validate_evaluation")
 @patch("imia.adaptive_proof_search.validate_strategy_adaptation_report")
 def test_accepted_lean_execution_is_only_review_handoff(self,v,s):
  d,a,t,r=fixture()
  out=execute_adaptive_proof_search(d,a,(t,),runner=lambda *args,**kwargs:r)
  self.assertEqual(out.execution_status,"LEAN_ACCEPTED")
  self.assertEqual(out.decision,"FORMAL_CHECK_RECORDED_REQUIRES_PROOF_REVIEW")
  self.assertEqual(out.proof_validity,"NOT_ASSESSED")

 @patch("imia.adaptive_proof_search.validate_evaluation")
 @patch("imia.adaptive_proof_search.validate_strategy_adaptation_report")
 def test_lean_rejection_is_preserved(self,v,s):
  d,a,t,r=fixture("LEAN_REJECTED")
  out=execute_adaptive_proof_search(d,a,(t,),runner=lambda *args,**kwargs:r)
  self.assertEqual(out.decision,"FORMAL_CHECK_REJECTED")

 @patch("imia.adaptive_proof_search.validate_evaluation")
 @patch("imia.adaptive_proof_search.validate_strategy_adaptation_report")
 def test_timeout_is_inconclusive(self,v,s):
  d,a,t,r=fixture("TIMEOUT")
  out=execute_adaptive_proof_search(d,a,(t,),runner=lambda *args,**kwargs:r)
  self.assertEqual(out.decision,"FORMAL_CHECK_INCONCLUSIVE")

 @patch("imia.adaptive_proof_search.validate_evaluation")
 @patch("imia.adaptive_proof_search.validate_strategy_adaptation_report")
 def test_no_promising_strategy_blocks(self,v,s):
  d,a,t,r=fixture(); a.selected_strategy_id=""
  with self.assertRaises(ValueError): execute_adaptive_proof_search(d,a,(t,),runner=lambda *args,**kwargs:r)

 @patch("imia.adaptive_proof_search.validate_evaluation")
 @patch("imia.adaptive_proof_search.validate_strategy_adaptation_report")
 def test_selected_strategy_must_be_promising(self,v,s):
  d,a,t,r=fixture(); a.recommendations=(SimpleNamespace(strategy_id="strategy-1",status="BLOCKED"),)
  with self.assertRaises(ValueError): execute_adaptive_proof_search(d,a,(t,),runner=lambda *args,**kwargs:r)

 @patch("imia.adaptive_proof_search.validate_evaluation")
 @patch("imia.adaptive_proof_search.validate_strategy_adaptation_report")
 def test_missing_selected_task_blocks(self,v,s):
  d,a,t,r=fixture()
  with self.assertRaises(ValueError): execute_adaptive_proof_search(d,a,(),runner=lambda *args,**kwargs:r)

 @patch("imia.adaptive_proof_search.validate_evaluation")
 @patch("imia.adaptive_proof_search.validate_strategy_adaptation_report")
 def test_candidate_binding_mismatch_blocks(self,v,s):
  d,a,t,r=fixture()
  from dataclasses import replace
  wrong=create_formalization_task(task_id="task-1",strategy_id="strategy-1",candidate_id="other",problem_id="riemann-hypothesis",statement_id="stmt-1",statement_version=2,statement_sha256="b"*64,source_sha256=SHA,source_path="Candidate.lean",project_dir="formal/lean",reviewed_specification=t.reviewed_specification)
  with self.assertRaises(ValueError): execute_adaptive_proof_search(d,a,(wrong,),runner=lambda *args,**kwargs:r)

 @patch("imia.adaptive_proof_search.validate_evaluation")
 @patch("imia.adaptive_proof_search.validate_strategy_adaptation_report")
 def test_stale_statement_binding_blocks(self,v,s):
  d,a,t,r=fixture()
  wrong=create_formalization_task(task_id="task-1",strategy_id="strategy-1",candidate_id="candidate-1",problem_id="riemann-hypothesis",statement_id="stale",statement_version=2,statement_sha256="b"*64,source_sha256=SHA,source_path="Candidate.lean",project_dir="formal/lean",reviewed_specification=t.reviewed_specification)
  with self.assertRaises(ValueError): execute_adaptive_proof_search(d,a,(wrong,),runner=lambda *args,**kwargs:r)

 @patch("imia.adaptive_proof_search.validate_evaluation")
 @patch("imia.adaptive_proof_search.validate_strategy_adaptation_report")
 def test_tampered_execution_record_rejected(self,v,s):
  d,a,t,r=fixture(); r["payload"]["status"]="LEAN_REJECTED"
  with self.assertRaises(ValueError): execute_adaptive_proof_search(d,a,(t,),runner=lambda *args,**kwargs:r)

 @patch("imia.adaptive_proof_search.validate_evaluation")
 @patch("imia.adaptive_proof_search.validate_strategy_adaptation_report")
 def test_execution_candidate_mismatch_rejected(self,v,s):
  d,a,t,r=fixture(); r["payload"]["candidate_id"]="other"; r["sha256"]=digest(r["payload"])
  with self.assertRaises(ValueError): execute_adaptive_proof_search(d,a,(t,),runner=lambda *args,**kwargs:r)

 @patch("imia.adaptive_proof_search.validate_evaluation")
 @patch("imia.adaptive_proof_search.validate_strategy_adaptation_report")
 def test_duplicate_strategy_tasks_rejected(self,v,s):
  d,a,t,r=fixture()
  with self.assertRaises(ValueError): execute_adaptive_proof_search(d,a,(t,t),runner=lambda *args,**kwargs:r)

 @patch("imia.adaptive_proof_search.validate_evaluation")
 @patch("imia.adaptive_proof_search.validate_strategy_adaptation_report")
 def test_report_integrity_and_nonpromotion(self,v,s):
  d,a,t,r=fixture(); out=execute_adaptive_proof_search(d,a,(t,),runner=lambda *args,**kwargs:r)
  validate_adaptive_proof_execution(out)
  self.assertFalse(out.claim_state_mutated)
  self.assertEqual(out.theorem_resolution,"NOT_ASSESSED")

 def test_task_digest_tampering_rejected(self):
  d,a,t,r=fixture()
  from dataclasses import replace
  bad=replace(t,source_path="evil.lean")
  with self.assertRaises(ValueError): bad.validate()

if __name__=="__main__": unittest.main()
