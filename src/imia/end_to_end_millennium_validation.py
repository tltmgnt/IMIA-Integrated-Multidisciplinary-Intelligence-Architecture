"""End-to-end validation harness for six open Millennium research campaigns."""
from dataclasses import asdict, dataclass
import hashlib, json, re
from .millennium_adapters import OPEN, SOLVED, get_problem_adapter

OPEN_PROBLEM_IDS = ("riemann-hypothesis", "p-vs-np", "navier-stokes", "yang-mills", "hodge-conjecture", "birch-swinnerton-dyer")
STAGES = ("STATEMENT_INGESTION", "STRUCTURAL_DECOMPOSITION", "HYPOTHESIS_GENERATION", "RESEARCH_EXECUTION", "COUNTEREXAMPLE_ANALYSIS", "REPRODUCIBILITY", "FORMAL_VERIFICATION", "INDEPENDENT_REVIEW")
STAGE_STATES = frozenset({"COMPLETE", "PARTIAL", "BLOCKED", "INCONCLUSIVE", "FAILED", "NOT_STARTED"})
ADVERSE = frozenset({"REJECTED", "CONTRADICTED", "DIVERGENT", "NOT_REPRODUCED", "INCONCLUSIVE", "FAILED", "BLOCKED"})
PROOF_VALIDITY, THEOREM_RESOLUTION = "NOT_VERIFIED", "NOT_ASSESSED"

def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()
def _required(value, name):
    if not isinstance(value, str) or not value.strip(): raise ValueError(name + " is required")
def _sha(value, name):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value): raise ValueError(name + " must be lowercase SHA-256")

@dataclass(frozen=True)
class ValidationBinding:
    campaign_id: str
    problem_id: str
    candidate_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    def validate(self):
        for n in ("campaign_id", "problem_id", "candidate_id", "statement_id"): _required(getattr(self,n), n)
        if self.problem_id not in OPEN_PROBLEM_IDS or get_problem_adapter(self.problem_id).status != OPEN: raise ValueError("only six open Millennium problems are eligible")
        if isinstance(self.statement_version,bool) or not isinstance(self.statement_version,int) or self.statement_version < 1: raise ValueError("statement_version must be positive")
        _sha(self.statement_sha256,"statement_sha256"); _sha(self.source_sha256,"source_sha256")

@dataclass(frozen=True)
class StageRecord:
    stage: str
    state: str
    outcome: str
    candidate_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    evidence_sha256: str
    notes: str
    record_sha256: str
    def payload(self): return {k:v for k,v in asdict(self).items() if k!="record_sha256"}
    def validate(self):
        if self.stage not in STAGES or self.state not in STAGE_STATES: raise ValueError("unsupported stage or state")
        for n in ("outcome","candidate_id","statement_id"): _required(getattr(self,n),n)
        if isinstance(self.statement_version,bool) or not isinstance(self.statement_version,int) or self.statement_version < 1: raise ValueError("stage statement_version must be positive")
        for n in ("statement_sha256","source_sha256","evidence_sha256","record_sha256"): _sha(getattr(self,n),n)
        if self.record_sha256 != _digest(self.payload()): raise ValueError("stage record digest mismatch")

@dataclass(frozen=True)
class CampaignValidation:
    binding: ValidationBinding
    stage_records: tuple
    missing_stages: tuple
    stale_stages: tuple
    incomplete_stages: tuple
    adverse_stages: tuple
    blockers: tuple
    stage_coverage: float
    workflow_completion: float
    decision: str
    assessment_sha256: str
    proof_validity: str = PROOF_VALIDITY
    theorem_resolution: str = THEOREM_RESOLUTION
    claim_state_mutated: bool = False

@dataclass(frozen=True)
class PortfolioValidation:
    portfolio_id: str
    campaign_reports: tuple
    expected_problem_ids: tuple
    covered_problem_ids: tuple
    missing_problem_ids: tuple
    ready_campaign_count: int
    total_campaign_count: int
    decision: str
    report_sha256: str
    proof_validity: str = PROOF_VALIDITY
    theorem_resolution: str = THEOREM_RESOLUTION
    claim_state_mutated: bool = False

def create_stage_record(*, stage, state, outcome, binding, evidence_sha256, notes=""):
    if not isinstance(binding,ValidationBinding): raise ValueError("ValidationBinding required")
    binding.validate()
    p={"stage":stage,"state":state,"outcome":outcome,"candidate_id":binding.candidate_id,"statement_id":binding.statement_id,"statement_version":binding.statement_version,"statement_sha256":binding.statement_sha256,"source_sha256":binding.source_sha256,"evidence_sha256":evidence_sha256,"notes":notes}
    r=StageRecord(**p,record_sha256=_digest(p)); r.validate(); return r

def assess_campaign(binding, stage_records):
    if not isinstance(binding,ValidationBinding): raise ValueError("ValidationBinding required")
    binding.validate(); records=tuple(stage_records)
    if len({x.stage for x in records}) != len(records): raise ValueError("duplicate pipeline stage")
    for x in records: x.validate()
    by={x.stage:x for x in records}; missing=[]; stale=[]; incomplete=[]; adverse=[]; blockers=[]
    for stage in STAGES:
        x=by.get(stage)
        if x is None: missing.append(stage); blockers.append("MISSING_STAGE:"+stage); continue
        exact=(x.candidate_id,x.statement_id,x.statement_version,x.statement_sha256,x.source_sha256)==(binding.candidate_id,binding.statement_id,binding.statement_version,binding.statement_sha256,binding.source_sha256)
        if not exact: stale.append(stage); blockers.append("STALE_BINDING:"+stage)
        if x.state!="COMPLETE": incomplete.append(stage); blockers.append("STAGE_"+x.state+":"+stage)
        if x.outcome.upper() in ADVERSE: adverse.append(stage); blockers.append("ADVERSE_OUTCOME:"+stage+":"+x.outcome)
        if not x.evidence_sha256: blockers.append("MISSING_EVIDENCE_DIGEST:"+stage)
    coverage=sum(bool(x.evidence_sha256) for x in records)/len(STAGES)
    completion=sum(x.state=="COMPLETE" for x in records)/len(STAGES)
    decision="READY_FOR_EXTERNAL_HUMAN_REVIEW" if not (missing or stale or incomplete or adverse or blockers) else "INCOMPLETE_OR_BLOCKED"
    p={"binding":asdict(binding),"stage_records":[asdict(x) for x in records],"missing_stages":missing,"stale_stages":stale,"incomplete_stages":incomplete,"adverse_stages":adverse,"blockers":blockers,"stage_coverage":coverage,"workflow_completion":completion,"decision":decision,"proof_validity":PROOF_VALIDITY,"theorem_resolution":THEOREM_RESOLUTION,"claim_state_mutated":False}
    return CampaignValidation(binding,records,tuple(missing),tuple(stale),tuple(incomplete),tuple(adverse),tuple(blockers),coverage,completion,decision,_digest(p))

def validate_campaign_report(report):
    if not isinstance(report,CampaignValidation) or assess_campaign(report.binding,report.stage_records)!=report: raise ValueError("campaign report integrity mismatch")
    if (report.proof_validity,report.theorem_resolution,report.claim_state_mutated)!=(PROOF_VALIDITY,THEOREM_RESOLUTION,False): raise ValueError("campaign report cannot promote theorem state")

def assess_portfolio(portfolio_id,campaign_reports):
    _required(portfolio_id,"portfolio_id"); reports=tuple(campaign_reports)
    for r in reports: validate_campaign_report(r)
    ids=[r.binding.problem_id for r in reports]
    if len(ids)!=len(set(ids)): raise ValueError("one campaign report per open problem")
    if set(ids)-set(OPEN_PROBLEM_IDS): raise ValueError("non-open problem in portfolio")
    covered=tuple(x for x in OPEN_PROBLEM_IDS if x in ids); missing=tuple(x for x in OPEN_PROBLEM_IDS if x not in ids)
    ready=sum(r.decision=="READY_FOR_EXTERNAL_HUMAN_REVIEW" for r in reports)
    decision="SIX_CAMPAIGN_WORKFLOW_VALIDATION_READY" if not missing and ready==6 else "PORTFOLIO_INCOMPLETE"
    p={"portfolio_id":portfolio_id,"campaign_reports":[asdict(x) for x in reports],"expected_problem_ids":list(OPEN_PROBLEM_IDS),"covered_problem_ids":list(covered),"missing_problem_ids":list(missing),"ready_campaign_count":ready,"total_campaign_count":len(reports),"decision":decision,"proof_validity":PROOF_VALIDITY,"theorem_resolution":THEOREM_RESOLUTION,"claim_state_mutated":False}
    return PortfolioValidation(portfolio_id,reports,OPEN_PROBLEM_IDS,covered,missing,ready,len(reports),decision,_digest(p))

def validate_portfolio_report(report):
    if not isinstance(report,PortfolioValidation) or assess_portfolio(report.portfolio_id,report.campaign_reports)!=report: raise ValueError("portfolio report integrity mismatch")
    if (report.proof_validity,report.theorem_resolution,report.claim_state_mutated)!=(PROOF_VALIDITY,THEOREM_RESOLUTION,False): raise ValueError("portfolio cannot promote theorem state")

def poincare_positive_control_allowed(*,research_mode):
    if research_mode not in {"HISTORICAL_REPRODUCTION","PIPELINE_POSITIVE_CONTROL"}: raise ValueError("Poincare is restricted to historical or positive-control use")
    if get_problem_adapter("poincare-conjecture").status!=SOLVED: raise ValueError("canonical solved-problem status mismatch")
    return True
