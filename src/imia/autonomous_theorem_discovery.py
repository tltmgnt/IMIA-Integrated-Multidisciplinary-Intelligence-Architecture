"""Evidence-bound evaluation of proposed theorem-discovery candidates.

Candidate proposals are supplied by upstream generators. This module evaluates
their bindings, corpus-scoped novelty declarations, counterexample probes, and
evidence signals; it does not invent mathematics or prove theorems.
"""
from dataclasses import asdict, dataclass
import hashlib, json, re
from .millennium_adapters import OPEN, get_problem_adapter

OPEN_PROBLEM_IDS=("riemann-hypothesis","p-vs-np","navier-stokes","yang-mills","hodge-conjecture","birch-swinnerton-dyer")
OUTCOMES=frozenset({"SUPPORTS","CONTRADICTS","NEUTRAL","INCONCLUSIVE"})
PROBE_STATES=frozenset({"NOT_RUN","NO_COUNTEREXAMPLE_FOUND","COUNTEREXAMPLE_FOUND","INCONCLUSIVE","FAILED"})
PROOF_VALIDITY="NOT_VERIFIED"
THEOREM_RESOLUTION="NOT_ASSESSED"

def _bytes(x): return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def _digest(x): return hashlib.sha256(_bytes(x)).hexdigest()
def _required(x,n):
    if not isinstance(x,str) or not x.strip(): raise ValueError(n+" is required")
def _sha(x,n):
    if not isinstance(x,str) or re.fullmatch(r"[0-9a-f]{64}",x) is None: raise ValueError(n+" must be lowercase SHA-256")

@dataclass(frozen=True)
class DiscoveryBinding:
    problem_id:str
    candidate_id:str
    obligation_id:str
    statement_id:str
    statement_version:int
    statement_sha256:str
    source_sha256:str
    def validate(self):
        for n in ("problem_id","candidate_id","obligation_id","statement_id"): _required(getattr(self,n),n)
        if self.problem_id not in OPEN_PROBLEM_IDS or get_problem_adapter(self.problem_id).status!=OPEN: raise ValueError("candidate must bind to an open Millennium problem")
        if isinstance(self.statement_version,bool) or not isinstance(self.statement_version,int) or self.statement_version<1: raise ValueError("statement_version must be positive")
        _sha(self.statement_sha256,"statement_sha256"); _sha(self.source_sha256,"source_sha256")

@dataclass(frozen=True)
class CandidateProposal:
    binding:DiscoveryBinding
    candidate_kind:str
    formal_or_informal_statement:str
    derivation_rationale:str
    parent_obligation_ids:tuple
    generator_id:str
    proposal_sha256:str
    def payload(self): return {k:(asdict(v) if k=="binding" else v) for k,v in asdict(self).items() if k!="proposal_sha256"}
    def validate(self):
        self.binding.validate()
        if self.candidate_kind not in {"LEMMA","CONJECTURE","DEFINITION","REDUCTION","INVARIANT"}: raise ValueError("unsupported candidate kind")
        for n in ("formal_or_informal_statement","derivation_rationale","generator_id"): _required(getattr(self,n),n)
        if not self.parent_obligation_ids or any(not isinstance(x,str) or not x.strip() for x in self.parent_obligation_ids): raise ValueError("at least one explicit proof-obligation reference is required")
        if len(set(self.parent_obligation_ids))!=len(self.parent_obligation_ids): raise ValueError("duplicate parent obligation")
        _sha(self.proposal_sha256,"proposal_sha256")
        if self.proposal_sha256!=_digest(self.payload()): raise ValueError("proposal digest mismatch")

def create_candidate_proposal(*,binding,candidate_kind,formal_or_informal_statement,derivation_rationale,parent_obligation_ids,generator_id):
    p={"binding":asdict(binding),"candidate_kind":candidate_kind,"formal_or_informal_statement":formal_or_informal_statement,"derivation_rationale":derivation_rationale,"parent_obligation_ids":tuple(parent_obligation_ids),"generator_id":generator_id}
    result=CandidateProposal(binding,candidate_kind,formal_or_informal_statement,derivation_rationale,tuple(parent_obligation_ids),generator_id,_digest(p))
    result.validate()
    return result

@dataclass(frozen=True)
class NoveltyAssessment:
    candidate_id:str
    corpus_id:str
    corpus_sha256:str
    search_method:str
    searched_record_count:int
    matches:tuple
    coverage_limitations:str
    assessment_sha256:str
    def validate(self):
        for n in ("candidate_id","corpus_id","search_method","coverage_limitations"): _required(getattr(self,n),n)
        _sha(self.corpus_sha256,"corpus_sha256")
        if isinstance(self.searched_record_count,bool) or not isinstance(self.searched_record_count,int) or self.searched_record_count<0: raise ValueError("searched_record_count must be nonnegative")
        if any(not isinstance(x,str) or not x.strip() for x in self.matches): raise ValueError("matches must be nonblank references")
        if self.assessment_sha256!=_digest({k:v for k,v in asdict(self).items() if k!="assessment_sha256"}): raise ValueError("novelty assessment digest mismatch")

def create_novelty_assessment(*,candidate_id,corpus_id,corpus_sha256,search_method,searched_record_count,matches=(),coverage_limitations):
    p={"candidate_id":candidate_id,"corpus_id":corpus_id,"corpus_sha256":corpus_sha256,"search_method":search_method,"searched_record_count":searched_record_count,"matches":tuple(matches),"coverage_limitations":coverage_limitations}
    r=NoveltyAssessment(**p,assessment_sha256=_digest(p)); r.validate(); return r

@dataclass(frozen=True)
class EvidenceObservation:
    evidence_id:str
    candidate_id:str
    outcome:str
    evidence_sha256:str
    reproducibility:str
    obligation_coverage_delta:float
    uncertainty_reduction:float
    def validate(self):
        for n in ("evidence_id","candidate_id","reproducibility"): _required(getattr(self,n),n)
        if self.outcome not in OUTCOMES: raise ValueError("unsupported evidence outcome")
        _sha(self.evidence_sha256,"evidence_sha256")
        for n in ("obligation_coverage_delta","uncertainty_reduction"):
            v=getattr(self,n)
            if isinstance(v,bool) or not isinstance(v,(int,float)) or not 0<=v<=1: raise ValueError(n+" must be in [0,1]")

@dataclass(frozen=True)
class CounterexampleAssessment:
    candidate_id:str
    probe_state:str
    probe_method:str
    probe_evidence_sha256:str
    unresolved_cases:tuple
    def validate(self):
        _required(self.candidate_id,"candidate_id"); _required(self.probe_method,"probe_method")
        if self.probe_state not in PROBE_STATES: raise ValueError("unsupported probe state")
        _sha(self.probe_evidence_sha256,"probe_evidence_sha256")
        if any(not isinstance(x,str) or not x.strip() for x in self.unresolved_cases): raise ValueError("unresolved cases must be references")

@dataclass(frozen=True)
class DiscoveryEvaluation:
    candidate_id:str
    binding:DiscoveryBinding
    novelty_status:str
    corpus_id:str
    corpus_sha256:str
    evidence_count:int
    supporting_count:int
    contradicting_count:int
    reproducible_count:int
    counterexample_state:str
    score:float
    recommendation:str
    blockers:tuple
    evaluation_sha256:str
    proof_validity:str=PROOF_VALIDITY
    theorem_resolution:str=THEOREM_RESOLUTION
    claim_state_mutated:bool=False

def evaluate_candidate(proposal,novelty,evidence_observations,counterexample,*,expected_binding):
    proposal.validate()
    if not isinstance(expected_binding,DiscoveryBinding): raise ValueError("expected binding required")
    expected_binding.validate()
    if proposal.binding!=expected_binding: raise ValueError("candidate statement/source binding is stale or mismatched")
    if not isinstance(novelty,NoveltyAssessment): raise ValueError("novelty assessment required")
    novelty.validate()
    if novelty.candidate_id!=proposal.binding.candidate_id: raise ValueError("novelty assessment candidate mismatch")
    observations=tuple(evidence_observations)
    if len({x.evidence_id for x in observations})!=len(observations): raise ValueError("duplicate evidence identifier")
    for x in observations:
        x.validate()
        if x.candidate_id!=proposal.binding.candidate_id: raise ValueError("evidence candidate mismatch")
    if not isinstance(counterexample,CounterexampleAssessment): raise ValueError("counterexample assessment required")
    counterexample.validate()
    if counterexample.candidate_id!=proposal.binding.candidate_id: raise ValueError("counterexample candidate mismatch")
    blockers=[]
    if novelty.matches: blockers.append("POTENTIAL_DUPLICATE_WITHIN_DECLARED_CORPUS")
    if not novelty.searched_record_count: blockers.append("NO_CORPUS_RECORDS_SEARCHED")
    if counterexample.probe_state in {"NOT_RUN","INCONCLUSIVE","FAILED"}: blockers.append("COUNTEREXAMPLE_ANALYSIS_INCOMPLETE")
    if counterexample.probe_state=="COUNTEREXAMPLE_FOUND": blockers.append("COUNTEREXAMPLE_REQUIRES_RESOLUTION")
    if counterexample.unresolved_cases: blockers.append("UNRESOLVED_COUNTEREXAMPLE_CASES")
    if any(x.outcome=="CONTRADICTS" for x in observations): blockers.append("CONTRADICTORY_EVIDENCE_REQUIRES_REVIEW")
    if any(x.outcome=="INCONCLUSIVE" for x in observations): blockers.append("INCONCLUSIVE_EVIDENCE")
    support=sum(x.outcome=="SUPPORTS" for x in observations)
    contradict=sum(x.outcome=="CONTRADICTS" for x in observations)
    reproducible=sum(x.reproducibility=="REPRODUCED" and x.outcome=="SUPPORTS" for x in observations)
    coverage=sum(x.obligation_coverage_delta for x in observations)/max(1,len(observations))
    uncertainty=sum(x.uncertainty_reduction for x in observations)/max(1,len(observations))
    repro=reproducible/max(1,support)
    novelty_signal=1.0 if not novelty.matches and novelty.searched_record_count>0 else 0.0
    score=round(max(0.0,min(1.0,0.20*novelty_signal+0.25*coverage+0.20*uncertainty+0.25*repro+0.10*(support/max(1,len(observations)))-0.25*(contradict/max(1,len(observations))))),6)
    recommendation="HOLD_FOR_REVIEW"
    if not blockers and support and reproducible: recommendation="ELIGIBLE_FOR_FORMALIZATION_REVIEW"
    elif contradict or counterexample.probe_state=="COUNTEREXAMPLE_FOUND": recommendation="REVISE_OR_REJECT_CANDIDATE"
    elif not observations or not support: recommendation="GATHER_MORE_EVIDENCE"
    p={"candidate_id":proposal.binding.candidate_id,"binding":asdict(proposal.binding),"novelty_status":"POTENTIALLY_NOVEL_IN_DECLARED_CORPUS" if novelty_signal else "MATCHES_FOUND_OR_UNASSESSED","corpus_id":novelty.corpus_id,"corpus_sha256":novelty.corpus_sha256,"evidence_count":len(observations),"supporting_count":support,"contradicting_count":contradict,"reproducible_count":reproducible,"counterexample_state":counterexample.probe_state,"score":score,"recommendation":recommendation,"blockers":blockers,"proof_validity":PROOF_VALIDITY,"theorem_resolution":THEOREM_RESOLUTION,"claim_state_mutated":False}
    return DiscoveryEvaluation(proposal.binding.candidate_id,proposal.binding,p["novelty_status"],novelty.corpus_id,novelty.corpus_sha256,len(observations),support,contradict,reproducible,counterexample.probe_state,score,recommendation,tuple(blockers),_digest(p))

def validate_evaluation(report):
    if not isinstance(report,DiscoveryEvaluation): raise ValueError("DiscoveryEvaluation required")
    if (report.proof_validity,report.theorem_resolution,report.claim_state_mutated)!=(PROOF_VALIDITY,THEOREM_RESOLUTION,False): raise ValueError("discovery evaluation cannot promote theorem state")
    _sha(report.evaluation_sha256,"evaluation_sha256")
