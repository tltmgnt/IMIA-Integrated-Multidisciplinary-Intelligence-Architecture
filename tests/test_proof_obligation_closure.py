import hashlib, json, unittest
from dataclasses import replace
from imia.lean_tactic_search import create_lean_tactic_candidate, run_lean_tactic_search
from imia.proof_obligation_closure import (
    ObligationSpec, assess_obligation_closure, validate_obligation_closure_report,
)
SHA="a"*64
STMT="b"*64
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False,default=str).encode()).hexdigest()
def search(oid, statement_id=None, statement_sha=STMT, source_sha=SHA, status="LEAN_ACCEPTED"):
    sid=statement_id or "stmt-"+oid
    spec={"schema":"imia.reviewed-lean-specification.v1","specification_id":"spec-"+oid,
          "target_claim_id":"claim","theorem_name":"Theorem_"+oid.replace("-","_"),
          "source_path":oid+".lean","source_sha256":source_sha,"proposition":"True",
          "reviewer":"reviewer","reviewed_at":"2026-12-22T00:00:00Z",
          "review_attestation":"Reviewed exact statement and source binding."}
    candidate=create_lean_tactic_candidate(candidate_id="cand-"+oid,strategy_id="strat-"+oid,
        problem_id="riemann-hypothesis",statement_id=sid,statement_version=1,
        statement_sha256=statement_sha,source_path=oid+".lean",source_sha256=source_sha,
        project_dir="/lean/project",reviewed_specification=spec)
    payload={"schema":"imia.g6.candidate-execution.v1","candidate_id":"cand-"+oid,
        "specification_id":"spec-"+oid,"target_claim_id":"claim","theorem_name":spec["theorem_name"],
        "source_sha256":source_sha,"status":status,"proof_registry_mutated":False,
        "claim_promoted":False,"proof_validity":"NOT_ASSESSED"}
    class Runner:
        def __call__(self,*args,**kwargs): return {"payload":payload,"sha256":digest(payload)}
    return run_lean_tactic_search("search-"+oid,[candidate],runner=Runner())
def obligation(oid, deps=(), stmt=None, source=SHA, problem="riemann-hypothesis", claim="claim"):
    return ObligationSpec(oid,claim,problem,"stmt-"+oid,1,stmt or STMT,source,tuple(deps))
class ProofObligationClosureTests(unittest.TestCase):
    def test_all_reachable_have_evidence(self):
        rows=[obligation("root",("lemma",)),obligation("lemma")]
        reports=[search("root"),search("lemma")]
        result=assess_obligation_closure("claim",rows,reports,{"root":"search-root","lemma":"search-lemma"})
        self.assertEqual(result.decision,"ALL_REACHABLE_OBLIGATIONS_HAVE_LEAN_EVIDENCE_REQUIRES_PROOF_REVIEW")
        self.assertEqual(result.evidence_coverage,1.0)
    def test_missing_report_blocks_root(self):
        rows=[obligation("root",("lemma",)),obligation("lemma")]
        result=assess_obligation_closure("claim",rows,[search("root")],{"root":"search-root"})
        self.assertEqual(result.missing_obligations,("lemma",))
        self.assertIn("root",result.unresolved_obligations)
    def test_dependency_propagates_blocker(self):
        rows=[obligation("root",("lemma",)),obligation("lemma")]
        result=assess_obligation_closure("claim",rows,[search("root"),search("lemma",status="LEAN_REJECTED")],
            {"root":"search-root","lemma":"search-lemma"})
        states={x.obligation_id:x.evidence_state for x in result.evidence}
        self.assertEqual(states["root"],"BLOCKED")
        self.assertIn(("root","lemma"),result.blocked_dependencies)
    def test_statement_digest_mismatch_blocks(self):
        rows=[obligation("root",stmt="c"*64)]
        result=assess_obligation_closure("claim",rows,[search("root")],{"root":"search-root"})
        self.assertIn("root",result.unresolved_obligations)
    def test_statement_id_mismatch_blocks(self):
        rows=[obligation("root")]
        report=search("root",statement_id="other")
        result=assess_obligation_closure("claim",rows,[report],{"root":"search-root"})
        self.assertIn("root",result.unresolved_obligations)
    def test_source_digest_mismatch_blocks(self):
        rows=[obligation("root",source="c"*64)]
        result=assess_obligation_closure("claim",rows,[search("root")],{"root":"search-root"})
        self.assertIn("root",result.unresolved_obligations)
    def test_dependency_cycle_rejected(self):
        rows=[obligation("root",("lemma",)),obligation("lemma",("root",))]
        with self.assertRaises(ValueError):
            assess_obligation_closure("claim",rows,[],{})
    def test_unknown_dependency_rejected(self):
        with self.assertRaises(ValueError):
            assess_obligation_closure("claim",[obligation("root",("missing",))],[],{})
    def test_cross_problem_dependency_rejected(self):
        rows=[obligation("root",("other",)),obligation("other",problem="p-vs-np")]
        with self.assertRaises(ValueError):
            assess_obligation_closure("claim",rows,[],{})
    def test_duplicate_obligation_rejected(self):
        with self.assertRaises(ValueError):
            assess_obligation_closure("claim",[obligation("root"),obligation("root")],[],{})
    def test_search_report_cannot_be_reused(self):
        rows=[obligation("root"),obligation("lemma")]
        report=search("root")
        with self.assertRaises(ValueError):
            assess_obligation_closure("claim",rows,[report],{"root":"search-root","lemma":"search-root"})
    def test_extra_unreachable_assignment_rejected(self):
        rows=[obligation("root"),obligation("orphan",claim="other")]
        with self.assertRaises(ValueError):
            assess_obligation_closure("claim",rows,[search("root"),search("orphan")],
                {"root":"search-root","orphan":"search-orphan"})
    def test_report_digest_tampering_detected(self):
        rows=[obligation("root")]
        result=assess_obligation_closure("claim",rows,[search("root")],{"root":"search-root"})
        with self.assertRaises(ValueError):
            validate_obligation_closure_report(replace(result,evidence_coverage=0.5))
    def test_proof_state_never_promoted(self):
        rows=[obligation("root")]
        result=assess_obligation_closure("claim",rows,[search("root")],{"root":"search-root"})
        self.assertEqual(result.proof_validity,"NOT_ASSESSED")
        self.assertEqual(result.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(result.claim_state_mutated)
    def test_unreachable_obligation_not_in_closure(self):
        rows=[obligation("root"),obligation("orphan",claim="other")]
        result=assess_obligation_closure("claim",rows,[search("root")],{"root":"search-root"})
        self.assertEqual(result.reachable_obligations,("root",))
if __name__=="__main__": unittest.main()
