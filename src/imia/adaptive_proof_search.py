"""Route an evidence-selected proof strategy into the reviewed Lean runner.

This adapter executes an already registered, source-bound Lean formalization.
It does not synthesize tactics or proof terms, and Lean acceptance is not
mathematical proof acceptance or a Millennium Problem solution.
"""
from dataclasses import asdict, dataclass
import hashlib, json, re
from typing import Any, Callable, Iterable
from .autonomous_theorem_discovery import DiscoveryEvaluation, validate_evaluation
from .proof_strategy_adaptation import (
    StrategyAdaptationReport, validate_strategy_adaptation_report,
)
from .g6_candidate_execution import execute_candidate, verify_candidate_record

def _canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False,default=str).encode()
def _digest(x): return hashlib.sha256(_canonical(x)).hexdigest()
def _required(x,n):
    if not isinstance(x,str) or not x.strip(): raise ValueError(n+" is required")
def _sha(x,n):
    if not isinstance(x,str) or re.fullmatch(r"[0-9a-f]{64}",x) is None: raise ValueError(n+" must be lowercase SHA-256")

@dataclass(frozen=True)
class FormalizationTask:
    task_id: str
    strategy_id: str
    candidate_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    source_path: str
    project_dir: str
    reviewed_specification: dict[str,Any]
    task_sha256: str
    def payload(self):
        return {k:v for k,v in asdict(self).items() if k!="task_sha256"}
    def validate(self):
        for n in ("task_id","strategy_id","candidate_id","problem_id","statement_id","source_path","project_dir"):
            _required(getattr(self,n),n)
        if isinstance(self.statement_version,bool) or not isinstance(self.statement_version,int) or self.statement_version<1:
            raise ValueError("statement_version must be positive")
        _sha(self.statement_sha256,"statement_sha256"); _sha(self.source_sha256,"source_sha256")
        spec=self.reviewed_specification
        if not isinstance(spec,dict) or spec.get("schema")!="imia.reviewed-lean-specification.v1":
            raise ValueError("reviewed Lean specification manifest required")
        if spec.get("source_path")!=self.source_path or spec.get("source_sha256")!=self.source_sha256:
            raise ValueError("reviewed specification source binding mismatch")
        for n in ("specification_id","target_claim_id","theorem_name","proposition","reviewer","reviewed_at","review_attestation"):
            _required(spec.get(n), "reviewed_specification."+n)
        if self.task_sha256!=_digest(self.payload()): raise ValueError("formalization task digest mismatch")

def create_formalization_task(*,task_id,strategy_id,candidate_id,problem_id,statement_id,
    statement_version,statement_sha256,source_sha256,source_path,project_dir,reviewed_specification):
    p={"task_id":task_id,"strategy_id":strategy_id,"candidate_id":candidate_id,"problem_id":problem_id,
       "statement_id":statement_id,"statement_version":statement_version,"statement_sha256":statement_sha256,
       "source_sha256":source_sha256,"source_path":source_path,"project_dir":project_dir,
       "reviewed_specification":reviewed_specification}
    result=FormalizationTask(**p,task_sha256=_digest(p)); result.validate(); return result

@dataclass(frozen=True)
class AdaptiveProofExecution:
    task_id:str
    strategy_id:str
    candidate_id:str
    problem_id:str
    selected_strategy_status:str
    execution_status:str
    execution_record_sha256:str
    source_sha256:str
    statement_id:str
    statement_version:int
    blockers:tuple[str,...]
    decision:str
    report_sha256:str
    proof_validity:str="NOT_ASSESSED"
    theorem_resolution:str="NOT_ASSESSED"
    claim_state_mutated:bool=False

def execute_adaptive_proof_search(discovery:DiscoveryEvaluation,
    adaptation:StrategyAdaptationReport,tasks:Iterable[FormalizationTask],*,
    runner:Callable[...,dict]=execute_candidate)->AdaptiveProofExecution:
    """Execute only the deterministic top promising strategy, with exact bindings."""
    validate_evaluation(discovery)
    validate_strategy_adaptation_report(adaptation)
    if not callable(runner): raise ValueError("runner must be callable")
    rows=tuple(tasks)
    if not rows: raise ValueError("at least one formalization task is required")
    for task in rows: task.validate()
    task_ids=[x.task_id for x in rows]
    if len(task_ids)!=len(set(task_ids)): raise ValueError("duplicate formalization task ID")
    strategy_ids=[x.strategy_id for x in rows]
    if len(strategy_ids)!=len(set(strategy_ids)): raise ValueError("one task per strategy is allowed")
    selected=adaptation.selected_strategy_id
    if not selected: raise ValueError("no PROMISING strategy is eligible for Lean execution")
    matches=[x for x in rows if x.strategy_id==selected]
    if len(matches)!=1: raise ValueError("exactly one task for selected strategy is required")
    task=matches[0]
    rec=[x for x in adaptation.recommendations if x.strategy_id==selected]
    if len(rec)!=1 or rec[0].status!="PROMISING": raise ValueError("selected strategy is not PROMISING")
    binding=discovery.binding
    if (task.candidate_id,task.problem_id,task.statement_id,task.statement_version,task.statement_sha256,task.source_sha256)!=(
        discovery.candidate_id,binding.problem_id,binding.statement_id,binding.statement_version,binding.statement_sha256,binding.source_sha256):
        raise ValueError("formalization task does not match current discovery statement/source")
    spec=task.reviewed_specification
    if spec["source_sha256"]!=binding.source_sha256 or spec["source_path"]!=task.source_path:
        raise ValueError("reviewed specification is not bound to current source")
    record=runner(task.candidate_id,task.source_path,project_dir=task.project_dir,
                  reviewed_specification=spec)
    check=verify_candidate_record(record)
    if not check["matches"] or check["candidate_id"]!=task.candidate_id:
        raise ValueError("Lean execution record integrity or candidate binding failure")
    payload=record["payload"]
    if payload["source_sha256"]!=task.source_sha256 or payload["specification_id"]!=spec["specification_id"]:
        raise ValueError("Lean execution record source/specification mismatch")
    status=payload["status"]
    decision={"LEAN_ACCEPTED":"FORMAL_CHECK_RECORDED_REQUIRES_PROOF_REVIEW",
              "LEAN_REJECTED":"FORMAL_CHECK_REJECTED",
              "TIMEOUT":"FORMAL_CHECK_INCONCLUSIVE"}[status]
    blockers=() if status=="LEAN_ACCEPTED" else ("LEAN_EXECUTION_DID_NOT_ACCEPT_SOURCE",)
    p={"task_id":task.task_id,"strategy_id":selected,"candidate_id":task.candidate_id,
       "problem_id":task.problem_id,"selected_strategy_status":rec[0].status,
       "execution_status":status,"execution_record_sha256":record["sha256"],
       "source_sha256":task.source_sha256,"statement_id":task.statement_id,
       "statement_version":task.statement_version,"blockers":blockers,"decision":decision,
       "proof_validity":"NOT_ASSESSED","theorem_resolution":"NOT_ASSESSED","claim_state_mutated":False}
    return AdaptiveProofExecution(task.task_id,selected,task.candidate_id,task.problem_id,
       rec[0].status,status,record["sha256"],task.source_sha256,task.statement_id,
       task.statement_version,blockers,decision,_digest(p))

def validate_adaptive_proof_execution(report:AdaptiveProofExecution):
    if not isinstance(report,AdaptiveProofExecution): raise ValueError("AdaptiveProofExecution required")
    p={k:v for k,v in asdict(report).items() if k=="task_id" or True}
    digest=p.pop("report_sha256")
    if _digest(p)!=digest: raise ValueError("adaptive proof execution digest mismatch")
    if (report.proof_validity,report.theorem_resolution,report.claim_state_mutated)!=("NOT_ASSESSED","NOT_ASSESSED",False):
        raise ValueError("Lean execution cannot promote proof or theorem state")
    if report.execution_status not in {"LEAN_ACCEPTED","LEAN_REJECTED","TIMEOUT"}:
        raise ValueError("unsupported Lean execution status")
    expected={"LEAN_ACCEPTED":"FORMAL_CHECK_RECORDED_REQUIRES_PROOF_REVIEW",
              "LEAN_REJECTED":"FORMAL_CHECK_REJECTED","TIMEOUT":"FORMAL_CHECK_INCONCLUSIVE"}[report.execution_status]
    if report.decision!=expected: raise ValueError("execution decision/status mismatch")
