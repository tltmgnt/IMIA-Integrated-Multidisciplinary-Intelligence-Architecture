import hashlib, json, unittest
from dataclasses import replace, asdict
from imia.lean_tactic_search import (
    create_lean_tactic_candidate, run_lean_tactic_search,
    validate_lean_tactic_search_report,
)

SHA="a"*64
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False,default=str).encode()).hexdigest()
def candidate(cid,priority=0,source_sha=SHA):
    spec={"schema":"imia.reviewed-lean-specification.v1","specification_id":"spec-"+cid,
          "target_claim_id":"claim-1","theorem_name":"MyProof","source_path":"Main.lean",
          "source_sha256":source_sha,"proposition":"True","reviewer":"reviewer",
          "reviewed_at":"2026-12-22T00:00:00Z","review_attestation":"Reviewed statement/source binding attestation."}
    return create_lean_tactic_candidate(candidate_id=cid,strategy_id="strategy-"+cid,
        problem_id="riemann-hypothesis",statement_id="statement-1",statement_version=1,
        statement_sha256="b"*64,source_path="Main.lean",source_sha256=source_sha,
        project_dir="/lean/project",reviewed_specification=spec,priority=priority)
def record(cid,source_sha=SHA,status="LEAN_REJECTED",spec_id=None):
    payload={"schema":"imia.g6.candidate-execution.v1","candidate_id":cid,
        "specification_id":spec_id or "spec-"+cid,"target_claim_id":"claim-1",
        "theorem_name":"MyProof","source_sha256":source_sha,"status":status,
        "proof_registry_mutated":False,"claim_promoted":False,"proof_validity":"NOT_ASSESSED"}
    return {"payload":payload,"sha256":digest(payload)}
class Runner:
    def __init__(self,statuses): self.statuses=list(statuses); self.calls=[]
    def __call__(self,cid,path,**kwargs):
        self.calls.append((cid,path,kwargs))
        status=self.statuses.pop(0)
        return record(cid,status=status)
class LeanTacticSearchTests(unittest.TestCase):
    def test_reject_then_accept_stops_search(self):
        runner=Runner(["LEAN_REJECTED","LEAN_ACCEPTED"])
        report=run_lean_tactic_search("s1",[candidate("b",1),candidate("a",0)],runner=runner)
        self.assertEqual([x.candidate_id for x in runner.calls],["a","b"])
        self.assertEqual(report.accepted_count,1)
        self.assertEqual(report.attempts[2].status,"NOT_RUN_AFTER_ACCEPTANCE")
        self.assertEqual(report.decision,"LEAN_CANDIDATE_ACCEPTED_REQUIRES_PROOF_REVIEW")
    def test_candidate_order_is_deterministic(self):
        runner=Runner(["LEAN_REJECTED","LEAN_REJECTED"])
        report=run_lean_tactic_search("s1",[candidate("z",2),candidate("a",0)],runner=runner)
        self.assertEqual(report.ordered_candidate_ids,("a","z"))
    def test_attempt_budget_limits_execution(self):
        runner=Runner(["LEAN_REJECTED"])
        report=run_lean_tactic_search("s1",[candidate("a"),candidate("b"),candidate("c")],
                                      max_attempts=1,runner=runner)
        self.assertEqual(report.attempted_count,1)
        self.assertEqual(report.skipped_count,2)
        self.assertEqual(report.decision,"SEARCH_BUDGET_EXHAUSTED_WITHOUT_ACCEPTED_CANDIDATE")
    def test_all_rejected_reports_exhausted(self):
        report=run_lean_tactic_search("s1",[candidate("a")],runner=Runner(["LEAN_REJECTED"]))
        self.assertEqual(report.decision,"SEARCH_EXHAUSTED_WITHOUT_ACCEPTED_CANDIDATE")
    def test_timeout_is_distinct(self):
        report=run_lean_tactic_search("s1",[candidate("a")],runner=Runner(["TIMEOUT"]))
        self.assertEqual(report.timeout_count,1)
    def test_duplicate_candidate_ids_rejected(self):
        with self.assertRaises(ValueError):
            run_lean_tactic_search("s1",[candidate("a"),candidate("a")],runner=Runner([]))
    def test_mixed_statement_bindings_rejected(self):
        other=replace(candidate("b"),statement_id="other")
        payload=other.payload()
        other=replace(other,candidate_sha256=digest(payload))
        with self.assertRaises(ValueError):
            run_lean_tactic_search("s1",[candidate("a"),other],runner=Runner([]))
    def test_candidate_digest_tampering_rejected(self):
        bad=replace(candidate("a"),priority=4)
        with self.assertRaises(ValueError):
            run_lean_tactic_search("s1",[bad],runner=Runner([]))
    def test_reviewed_source_binding_required(self):
        c=candidate("a")
        badspec=dict(c.reviewed_specification,source_sha256="c"*64)
        bad=replace(c,reviewed_specification=badspec)
        bad=replace(bad,candidate_sha256=digest(bad.payload()))
        with self.assertRaises(ValueError):
            run_lean_tactic_search("s1",[bad],runner=Runner([]))
    def test_execution_record_source_mismatch_rejected(self):
        class BadRunner:
            def __call__(self,cid,path,**kwargs): return record(cid,source_sha="d"*64)
        with self.assertRaises(ValueError):
            run_lean_tactic_search("s1",[candidate("a")],runner=BadRunner())
    def test_execution_record_spec_mismatch_rejected(self):
        class BadRunner:
            def __call__(self,cid,path,**kwargs): return record(cid,spec_id="wrong")
        with self.assertRaises(ValueError):
            run_lean_tactic_search("s1",[candidate("a")],runner=BadRunner())
    def test_execution_record_tampering_rejected(self):
        class BadRunner:
            def __call__(self,cid,path,**kwargs):
                r=record(cid); r["payload"]["status"]="LEAN_ACCEPTED"; return r
        with self.assertRaises(ValueError):
            run_lean_tactic_search("s1",[candidate("a")],runner=BadRunner())
    def test_attempt_budget_validated(self):
        with self.assertRaises(ValueError):
            run_lean_tactic_search("s1",[candidate("a")],max_attempts=0,runner=Runner([]))
    def test_timeout_bound_validated(self):
        with self.assertRaises(ValueError):
            run_lean_tactic_search("s1",[candidate("a")],timeout_seconds_per_attempt=601,runner=Runner([]))
    def test_report_digest_tampering_detected(self):
        report=run_lean_tactic_search("s1",[candidate("a")],runner=Runner(["LEAN_REJECTED"]))
        with self.assertRaises(ValueError):
            validate_lean_tactic_search_report(replace(report,accepted_count=1))
    def test_proof_state_never_promoted(self):
        report=run_lean_tactic_search("s1",[candidate("a")],runner=Runner(["LEAN_ACCEPTED"]))
        self.assertEqual(report.proof_validity,"NOT_ASSESSED")
        self.assertEqual(report.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)
        validate_lean_tactic_search_report(report)
    def test_actual_runner_receives_per_attempt_timeout(self):
        runner=Runner(["TIMEOUT"])
        run_lean_tactic_search("s1",[candidate("a")],timeout_seconds_per_attempt=9,runner=runner)
        self.assertEqual(runner.calls[0][2]["timeout_seconds"],9)
if __name__=="__main__": unittest.main()
