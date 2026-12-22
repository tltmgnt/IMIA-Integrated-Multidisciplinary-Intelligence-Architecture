"""Scale independent mathematical validation using authenticated review reports.

This layer consumes upstream discovery evaluations and cryptographically
validated independent-review/reproduction reports. It does not itself perform
review, rerun experiments, or prove mathematical claims.
"""
from dataclasses import asdict, dataclass
import hashlib, json, re
from .autonomous_theorem_discovery import DiscoveryEvaluation, validate_evaluation
from .authenticated_independent_verification import (
    AuthenticatedVerificationReport,
    validate_authenticated_verification_report,
)

def _canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str,allow_nan=False).encode()
def _digest(x): return hashlib.sha256(_canonical(x)).hexdigest()
def _required(x,n):
    if not isinstance(x,str) or not x.strip(): raise ValueError(n+" is required")
def _sha(x,n):
    if not isinstance(x,str) or re.fullmatch(r"[0-9a-f]{64}",x) is None: raise ValueError(n+" must be lowercase SHA-256")

@dataclass(frozen=True)
class IndependentValidationCase:
    discovery: DiscoveryEvaluation
    verification: AuthenticatedVerificationReport
    benchmark_result_sha256: str
    evidence_sha256: str
    def validate(self):
        validate_evaluation(self.discovery)
        validate_authenticated_independent_report(self.verification)
        _sha(self.benchmark_result_sha256,"benchmark_result_sha256")
        _sha(self.evidence_sha256,"evidence_sha256")
        matches=[x for x in self.verification.underlying_report.assessments
                 if x.candidate_id==self.discovery.candidate_id]
        if len(matches)!=1: raise ValueError("exactly one authenticated review assessment must match candidate")
        item=matches[0]
        b=self.discovery.binding
        if (item.statement_id,item.statement_version)!=(b.statement_id,b.statement_version):
            raise ValueError("independent report statement binding mismatch")
        if item.benchmark_result_sha256!=self.benchmark_result_sha256 or item.evidence_sha256!=self.evidence_sha256:
            raise ValueError("independent report benchmark/evidence binding mismatch")
        return item

def validate_authenticated_independent_report(report):
    validate_authenticated_verification_report(report)
    if len(report.authenticated_reviewer_ids)<2 or len(report.authenticated_organizations)<2:
        raise ValueError("at least two authenticated reviewers from two organizations required")
    if len(report.authenticated_runner_ids)<2 or len(report.authenticated_environment_ids)<2:
        raise ValueError("at least two authenticated reproduction runners and environments required")

@dataclass(frozen=True)
class IndependentCaseResult:
    candidate_id:str
    problem_id:str
    review_status:str
    reproduction_status:str
    reviewer_count:int
    organization_count:int
    runner_count:int
    environment_count:int
    benchmark_result_sha256:str
    evidence_sha256:str
    unresolved_issues:tuple
    decision:str
    result_sha256:str

@dataclass(frozen=True)
class ValidationPortfolio:
    portfolio_id:str
    case_results:tuple
    candidate_count:int
    review_ready_count:int
    reproduced_count:int
    challenged_count:int
    rejected_count:int
    blocked_count:int
    decision:str
    report_sha256:str
    proof_validity:str="NOT_VERIFIED"
    theorem_resolution:str="NOT_ASSESSED"
    claim_state_mutated:bool=False

def assess_independent_case(case):
    item=case.validate()
    report=case.verification
    issues=list(item.unresolved_issues)
    if item.review_status=="REJECTED": decision="REJECTED"
    elif item.review_status=="CHALLENGED": decision="CHALLENGED"
    elif item.review_status!="REVIEW_READY": decision="BLOCKED_INSUFFICIENT_REVIEW"
    elif item.reproduction_status!="REPRODUCED": decision="BLOCKED_INSUFFICIENT_REPRODUCTION"
    elif issues: decision="REVIEW_READY_WITH_UNRESOLVED_ISSUES"
    else: decision="INDEPENDENTLY_REVIEWED_AND_REPRODUCED"
    p={"candidate_id":case.discovery.candidate_id,"problem_id":case.discovery.binding.problem_id,
       "review_status":item.review_status,"reproduction_status":item.reproduction_status,
       "reviewer_count":len(report.authenticated_reviewer_ids),
       "organization_count":len(report.authenticated_organizations),
       "runner_count":len(report.authenticated_runner_ids),
       "environment_count":len(report.authenticated_environment_ids),
       "benchmark_result_sha256":case.benchmark_result_sha256,"evidence_sha256":case.evidence_sha256,
       "unresolved_issues":issues,"decision":decision}
    return IndependentCaseResult(p["candidate_id"],p["problem_id"],p["review_status"],p["reproduction_status"],
       p["reviewer_count"],p["organization_count"],p["runner_count"],p["environment_count"],
       p["benchmark_result_sha256"],p["evidence_sha256"],tuple(issues),decision,_digest(p))

def assess_validation_portfolio(portfolio_id,cases):
    _required(portfolio_id,"portfolio_id")
    items=tuple(cases)
    results=tuple(assess_independent_case(x) for x in items)
    ids=[x.candidate_id for x in results]
    if len(ids)!=len(set(ids)): raise ValueError("duplicate candidate in validation portfolio")
    ready=sum(x.decision=="INDEPENDENTLY_REVIEWED_AND_REPRODUCED" for x in results)
    challenged=sum(x.decision=="CHALLENGED" for x in results)
    rejected=sum(x.decision=="REJECTED" for x in results)
    blocked=sum(x.decision.startswith("BLOCKED") or x.decision.endswith("UNRESOLVED_ISSUES") for x in results)
    decision="ALL_CANDIDATES_INDEPENDENTLY_REVIEWED_AND_REPRODUCED" if results and ready==len(results) else "PORTFOLIO_REQUIRES_REVIEW"
    p={"portfolio_id":portfolio_id,"case_results":[asdict(x) for x in results],
       "candidate_count":len(results),"review_ready_count":sum(x.review_status=="REVIEW_READY" for x in results),
       "reproduced_count":sum(x.reproduction_status=="REPRODUCED" for x in results),
       "challenged_count":challenged,"rejected_count":rejected,"blocked_count":blocked,
       "decision":decision,"proof_validity":"NOT_VERIFIED","theorem_resolution":"NOT_ASSESSED","claim_state_mutated":False}
    return ValidationPortfolio(portfolio_id,results,len(results),p["review_ready_count"],p["reproduced_count"],
       challenged,rejected,blocked,decision,_digest(p))

def validate_validation_portfolio(report):
    if not isinstance(report,ValidationPortfolio): raise ValueError("ValidationPortfolio required")
    expected=assess_validation_portfolio(report.portfolio_id,()) if not report.case_results else None
    p={"portfolio_id":report.portfolio_id,"case_results":[asdict(x) for x in report.case_results],
       "candidate_count":report.candidate_count,"review_ready_count":report.review_ready_count,
       "reproduced_count":report.reproduced_count,"challenged_count":report.challenged_count,
       "rejected_count":report.rejected_count,"blocked_count":report.blocked_count,
       "decision":report.decision,"proof_validity":report.proof_validity,
       "theorem_resolution":report.theorem_resolution,"claim_state_mutated":report.claim_state_mutated}
    if _digest(p)!=report.report_sha256: raise ValueError("portfolio report digest mismatch")
    if (report.proof_validity,report.theorem_resolution,report.claim_state_mutated)!=("NOT_VERIFIED","NOT_ASSESSED",False):
        raise ValueError("independent validation cannot promote theorem state")
    if report.candidate_count!=len(report.case_results): raise ValueError("candidate count mismatch")
    if report.review_ready_count!=sum(x.review_status=="REVIEW_READY" for x in report.case_results): raise ValueError("review-ready count mismatch")
    if report.reproduced_count!=sum(x.reproduction_status=="REPRODUCED" for x in report.case_results): raise ValueError("reproduction count mismatch")
    if report.decision=="ALL_CANDIDATES_INDEPENDENTLY_REVIEWED_AND_REPRODUCED" and (not report.case_results or report.reproduced_count!=report.candidate_count):
        raise ValueError("portfolio decision exceeds case evidence")
