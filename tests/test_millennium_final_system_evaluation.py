import hashlib, json, unittest
from dataclasses import asdict, replace
from imia.millennium_adapters import list_problem_adapters
from imia.end_to_end_millennium_validation import (
    STAGES, ValidationBinding, create_stage_record, assess_campaign, assess_portfolio,
)
from imia.millennium_discovery_benchmark import (
    ProblemBenchmarkInput, evaluate_millennium_benchmark,
)
from imia.end_to_end_proof_assurance import ProofAssuranceCase, ProofAssuranceReport
from imia.independent_reproduction_portfolio import (
    ObligationReproductionResult, IndependentReproductionPortfolio,
)
from imia.millennium_final_system_evaluation import (
    ProblemFinalEvidence, evaluate_millennium_final_system,
    validate_millennium_final_evaluation,
)
SHA="a"*64
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False,default=str).encode()).hexdigest()
PROBLEMS=tuple(x.problem_id for x in list_problem_adapters(include_solved=False))
def redigest_assurance(report):
    payload={"workflow_id":report.workflow_id,"integrated_acceptance_sha256":report.integrated_acceptance_sha256,
        "external_audit_sha256":report.external_audit_sha256,"cases":[asdict(x) for x in report.cases],
        "case_count":report.case_count,"ready_count":report.ready_count,"blocked_count":report.blocked_count,
        "rejected_count":report.rejected_count,"decision":report.decision,"proof_validity":report.proof_validity,
        "theorem_resolution":report.theorem_resolution,"claim_state_mutated":report.claim_state_mutated}
    return replace(report,report_sha256=digest(payload))
def fixtures():
    campaigns=[]; benchmarks=[]; evidence=[]; assurance_cases=[]
    for pid in PROBLEMS:
        adapter=next(x for x in list_problem_adapters(include_solved=False) if x.problem_id==pid)
        cid="campaign-"+pid; claim="claim-"+pid; candidate="candidate-"+pid
        binding=ValidationBinding(cid,pid,candidate,"stmt-"+pid,1,SHA,"b"*64)
        stages=[create_stage_record(stage=stage,state="COMPLETE",outcome="RECORDED",
            binding=binding,evidence_sha256="c"*64) for stage in STAGES]
        campaigns.append(assess_campaign(binding,stages))
        track_states=tuple((x,"COMPLETE") for x in adapter.research_tracks)
        benchmarks.append(ProblemBenchmarkInput(
            campaign_id=cid,problem_id=pid,statement_id="stmt-"+pid,
            statement_version=1,statement_sha256=SHA,source_sha256="b"*64,
            completed_tracks=adapter.research_tracks,track_states=track_states,
            candidate_count=1,obligation_count=1,covered_obligation_count=1,
            evidence_count=1,supporting_evidence_count=1,contradicting_evidence_count=0,
            inconclusive_evidence_count=0,reproduced_candidate_count=1,
            independently_reviewed_candidate_count=1,lean_accepted_count=1,
            lean_rejected_count=0,lean_inconclusive_count=0,resource_units=1.0,
            elapsed_seconds=10.0,blockers=(),evidence_manifest_sha256="d"*64))
        result=ObligationReproductionResult("root",("r1","r2"),("runner1","runner2"),
            ("env1","env2"),2,0,0,0,
            "MULTI_ENVIRONMENT_REPRODUCTION_CONFIRMED_REQUIRES_FINAL_PROOF_REVIEW","")
        result=replace(result,result_sha256=digest({k:v for k,v in asdict(result).items() if k!="result_sha256"}))
        rp=IndependentReproductionPortfolio("rp-"+pid,claim,"e"*64,(result,),1,1,0,2,
            "PORTFOLIO_REPRODUCED_INDEPENDENTLY_REQUIRES_FINAL_PROOF_REVIEW","")
        rp=replace(rp,report_sha256=digest({k:v for k,v in asdict(rp).items() if k!="report_sha256"}))
        evidence.append(ProblemFinalEvidence(pid,claim,candidate,rp))
        case=ProofAssuranceCase("case-"+pid,claim,candidate,"ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW",
            "EXTERNAL_AUDIT_ACCEPTED_PENDING_FINAL_HUMAN_DECISION",
            "READY_FOR_FINAL_HUMAN_DECISION",(),(),
            (("integrated_acceptance_report_sha256","f"*64),("external_audit_report_sha256","1"*64)),
            "")
        case=replace(case,assessment_sha256=digest({**asdict(case),"assessment_sha256":""}))
        assurance_cases.append(case)
    campaign_portfolio=assess_portfolio("six-campaigns",campaigns)
    benchmark_report=evaluate_millennium_benchmark("six-benchmark",benchmarks)
    provisional=ProofAssuranceReport("six-assurance","2"*64,"3"*64,tuple(assurance_cases),
        len(assurance_cases),len(assurance_cases),0,0,"ALL_CASES_READY_FOR_FINAL_HUMAN_DECISION","")
    payload={"workflow_id":provisional.workflow_id,
        "integrated_acceptance_sha256":provisional.integrated_acceptance_sha256,
        "external_audit_sha256":provisional.external_audit_sha256,
        "cases":[asdict(x) for x in provisional.cases],"case_count":provisional.case_count,
        "ready_count":provisional.ready_count,"blocked_count":provisional.blocked_count,
        "rejected_count":provisional.rejected_count,"decision":provisional.decision,
        "proof_validity":provisional.proof_validity,"theorem_resolution":provisional.theorem_resolution,
        "claim_state_mutated":provisional.claim_state_mutated}
    assurance=replace(provisional,report_sha256=digest(payload))
    return campaign_portfolio,benchmark_report,assurance,evidence
class MillenniumFinalSystemEvaluationTests(unittest.TestCase):
    def evaluate(self, fx=None):
        cp,bm,pa,ev=fx or fixtures()
        return evaluate_millennium_final_system("final-eval",cp,bm,pa,ev)
    def test_all_six_ready_for_final_human_review(self):
        report=self.evaluate()
        self.assertEqual(report.human_review_eligible_count,6)
        self.assertEqual(report.decision,"SIX_PROBLEM_PORTFOLIO_ELIGIBLE_FOR_FINAL_HUMAN_REVIEW")
    def test_campaign_not_ready_blocks_problem(self):
        cp,bm,pa,ev=fixtures()
        from imia.end_to_end_millennium_validation import create_stage_record, assess_campaign
        original=cp.campaign_reports[0]
        binding=original.binding
        stages=list(original.stage_records)
        prior=stages[0]
        stages[0]=create_stage_record(stage=prior.stage,state="PARTIAL",outcome="INCOMPLETE",
            binding=binding,evidence_sha256="c"*64)
        first=assess_campaign(binding,stages)
        cp=assess_portfolio("six-campaigns",[first,*cp.campaign_reports[1:]])
        report=self.evaluate((cp,bm,pa,ev))
        self.assertEqual(report.blocked_count,1)
    def test_benchmark_campaign_mismatch_blocks(self):
        cp,bm,pa,ev=fixtures()
        results=list(bm.results)
        changed=replace(results[0],campaign_id="wrong",result_sha256="")
        changed=replace(changed,result_sha256=digest({k:v for k,v in asdict(changed).items() if k!="result_sha256"}))
        results[0]=changed
        altered=replace(bm,results=tuple(results),report_sha256="")
        altered=replace(altered,report_sha256=digest({k:v for k,v in asdict(altered).items() if k!="report_sha256"}))
        report=self.evaluate((cp,altered,pa,ev))
        self.assertIn("CAMPAIGN_BENCHMARK_IDENTITY_MISMATCH",report.assessments[0].blockers)
    def test_missing_assurance_case_blocks(self):
        cp,bm,pa,ev=fixtures()
        pa=replace(pa,cases=pa.cases[1:],case_count=5,ready_count=5,blocked_count=0,
            decision="ALL_CASES_READY_FOR_FINAL_HUMAN_DECISION",report_sha256="")
        pa=redigest_assurance(pa)
        report=self.evaluate((cp,bm,pa,ev))
        self.assertIn("MISSING_PROOF_ASSURANCE_CASE",report.assessments[0].blockers)
    def test_candidate_binding_mismatch_blocks(self):
        cp,bm,pa,ev=fixtures()
        ev[0]=replace(ev[0],candidate_id="other-candidate")
        report=self.evaluate((cp,bm,pa,ev))
        self.assertIn("CAMPAIGN_CANDIDATE_BINDING_MISMATCH",report.assessments[0].blockers)
        self.assertIn("ASSURANCE_CANDIDATE_BINDING_MISMATCH",report.assessments[0].blockers)
    def test_reproduction_blocked_blocks_problem(self):
        cp,bm,pa,ev=fixtures()
        rp=replace(ev[0].reproduction,decision="PORTFOLIO_INDEPENDENT_REPRODUCTION_BLOCKED",
            reproduced_obligation_count=0,blocked_obligation_count=1,report_sha256="")
        rp=replace(rp,report_sha256=digest({k:v for k,v in asdict(rp).items() if k!="report_sha256"}))
        ev[0]=replace(ev[0],reproduction=rp)
        report=self.evaluate((cp,bm,pa,ev))
        self.assertIn("INDEPENDENT_REPRODUCTION_NOT_CONFIRMED",report.assessments[0].blockers)
    def test_missing_problem_binding_rejected(self):
        cp,bm,pa,ev=fixtures()
        with self.assertRaisesRegex(ValueError,"exactly the six"):
            self.evaluate((cp,bm,pa,ev[:-1]))
    def test_duplicate_problem_binding_rejected(self):
        cp,bm,pa,ev=fixtures()
        with self.assertRaisesRegex(ValueError,"duplicate problem"):
            self.evaluate((cp,bm,pa,ev+[ev[0]]))
    def test_solved_poincare_not_in_open_problem_set(self):
        cp,bm,pa,ev=fixtures()
        extra=replace(ev[0],problem_id="poincare-conjecture")
        with self.assertRaisesRegex(ValueError,"six open"):
            self.evaluate((cp,bm,pa,ev[1:]+[extra]))
    def test_reproduction_claim_mismatch_rejected(self):
        cp,bm,pa,ev=fixtures()
        ev[0]=replace(ev[0],claim_id="wrong-claim")
        with self.assertRaisesRegex(ValueError,"claim binding"):
            self.evaluate((cp,bm,pa,ev))
    def test_campaign_digest_tampering_rejected(self):
        cp,bm,pa,ev=fixtures()
        cp=replace(cp,decision="SIX_CAMPAIGN_WORKFLOW_VALIDATION_READY")
        with self.assertRaises(ValueError):
            self.evaluate((cp,bm,pa,ev))
    def test_assurance_digest_tampering_rejected(self):
        cp,bm,pa,ev=fixtures()
        pa=replace(pa,ready_count=0)
        with self.assertRaises(ValueError):
            self.evaluate((cp,bm,pa,ev))
    def test_benchmark_digest_tampering_rejected(self):
        cp,bm,pa,ev=fixtures()
        bm=replace(bm,aggregate_candidate_count=999)
        with self.assertRaises(ValueError):
            self.evaluate((cp,bm,pa,ev))
    def test_final_report_tampering_detected(self):
        report=self.evaluate()
        with self.assertRaisesRegex(ValueError,"digest"):
            validate_millennium_final_evaluation(replace(report,blocked_count=1))
    def test_theorem_state_never_promoted(self):
        report=self.evaluate()
        self.assertEqual(report.proof_validity,"NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)
    def test_campaign_coverage_is_not_theorem_proof(self):
        report=self.evaluate()
        self.assertEqual(report.decision,"SIX_PROBLEM_PORTFOLIO_ELIGIBLE_FOR_FINAL_HUMAN_REVIEW")
        self.assertEqual(report.proof_validity,"NOT_VERIFIED")
    def test_empty_reproduction_closure_blocks(self):
        cp,bm,pa,ev=fixtures()
        rp=replace(ev[0].reproduction,reachable_obligation_count=0,
            reproduced_obligation_count=0,blocked_obligation_count=0,obligation_results=(),
            replay_record_count=0,decision="PORTFOLIO_INDEPENDENT_REPRODUCTION_BLOCKED",report_sha256="")
        rp=replace(rp,report_sha256=digest({k:v for k,v in asdict(rp).items() if k!="report_sha256"}))
        ev[0]=replace(ev[0],reproduction=rp)
        report=self.evaluate((cp,bm,pa,ev))
        self.assertIn("EMPTY_REACHABLE_PROOF_OBLIGATION_SET",report.assessments[0].blockers)
if __name__=="__main__": unittest.main()
