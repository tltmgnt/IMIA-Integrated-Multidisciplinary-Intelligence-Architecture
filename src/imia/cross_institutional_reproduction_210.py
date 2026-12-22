"""Cross-institutional independent reproduction and audit (Milestone 210).

Consumes signed execution attestations; it does not infer mathematical truth
from a successful process exit. Signature verification and reviewer identity
must be supplied by the authenticated trust services in Milestone 209.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib, json, re
from typing import Callable, Iterable

from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS

SHA=re.compile(r"^[0-9a-f]{64}$")
OUTCOMES=frozenset({"REPRODUCED","NOT_REPRODUCED","INCONCLUSIVE","FAILED"})
PROOF_VALIDITY="NOT_VERIFIED"
THEOREM_RESOLUTION="NOT_ASSESSED"

def canonical_bytes(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")
def digest(value): return hashlib.sha256(canonical_bytes(value)).hexdigest()
def _required(v,n):
    if not isinstance(v,str) or not v.strip(): raise ValueError(n+" is required")
def _sha(v,n):
    if not isinstance(v,str) or not SHA.fullmatch(v): raise ValueError(n+" must be lowercase SHA-256")
def _utc(v,n):
    _required(v,n)
    try: dt=datetime.fromisoformat(v.replace("Z","+00:00"))
    except ValueError as e: raise ValueError(n+" must be ISO-8601") from e
    if dt.tzinfo is None or dt.utcoffset() is None: raise ValueError(n+" must include timezone")
    return dt.astimezone(timezone.utc)

@dataclass(frozen=True)
class ReproductionPackage:
    package_id:str
    problem_id:str
    statement_id:str
    statement_version:int
    statement_sha256:str
    candidate_id:str
    source_sha256:str
    project_manifest_sha256:str
    toolchain_manifest_sha256:str
    environment_manifest_sha256:str
    expected_result_sha256:str
    required_scope:str="MATHEMATICAL_REVIEW"
    def validate(self):
        for n in ("package_id","statement_id","candidate_id","required_scope"): _required(getattr(self,n),n)
        if self.problem_id not in OPEN_PROBLEM_IDS: raise ValueError("only canonical open Millennium problems are eligible")
        if isinstance(self.statement_version,bool) or not isinstance(self.statement_version,int) or self.statement_version<1: raise ValueError("statement_version must be positive")
        for n in ("statement_sha256","source_sha256","project_manifest_sha256","toolchain_manifest_sha256","environment_manifest_sha256","expected_result_sha256"): _sha(getattr(self,n),n)
        if self.required_scope not in {"MATHEMATICAL_REVIEW","ADVERSARIAL_REVIEW","RESEARCH_GAP_CLOSURE"}: raise ValueError("unsupported scope")
        return self
    @property
    def package_sha256(self):
        self.validate(); return digest(asdict(self))

@dataclass(frozen=True)
class ReproductionAttestation:
    attestation_id:str
    package_sha256:str
    problem_id:str
    statement_sha256:str
    source_sha256:str
    project_manifest_sha256:str
    toolchain_manifest_sha256:str
    environment_manifest_sha256:str
    observed_result_sha256:str
    outcome:str
    organization_id:str
    reviewer_id:str
    runner_id:str
    environment_id:str
    issued_at_utc:str
    nonce:str
    key_id:str
    signature:str
    def unsigned_payload(self): return {k:v for k,v in asdict(self).items() if k!="signature"}
    def validate(self):
        for n in ("attestation_id","organization_id","reviewer_id","runner_id","environment_id","nonce","key_id","signature"): _required(getattr(self,n),n)
        for n in ("package_sha256","statement_sha256","source_sha256","project_manifest_sha256","toolchain_manifest_sha256","environment_manifest_sha256","observed_result_sha256"): _sha(getattr(self,n),n)
        if self.problem_id not in OPEN_PROBLEM_IDS or self.outcome not in OUTCOMES: raise ValueError("unsupported problem or outcome")
        _utc(self.issued_at_utc,"issued_at_utc")
        return self
    @property
    def attestation_sha256(self):
        self.validate(); return digest(asdict(self))

@dataclass(frozen=True)
class AttestationAssessment:
    attestation_id:str
    accepted:bool
    blockers:tuple[str,...]
    organization_id:str
    outcome:str
    attestation_sha256:str

@dataclass(frozen=True)
class ReproductionReport:
    package_sha256:str
    problem_id:str
    assessments:tuple[AttestationAssessment,...]
    accepted_organization_ids:tuple[str,...]
    accepted_runner_ids:tuple[str,...]
    accepted_environment_ids:tuple[str,...]
    reproduced_count:int
    not_reproduced_count:int
    inconclusive_count:int
    decision:str
    blockers:tuple[str,...]
    report_sha256:str
    proof_validity:str=PROOF_VALIDITY
    theorem_resolution:str=THEOREM_RESOLUTION
    claim_state_mutated:bool=False

def assess_attestation(row:ReproductionAttestation, package:ReproductionPackage, *,
                       trusted_signature_verifier:Callable[[str,bytes,str],bool],
                       reviewer_authorizer:Callable[[str,str,str],bool],
                       now_utc:str, consume_nonce:Callable[[str,str],bool]):
    row.validate(); package.validate(); now=_utc(now_utc,"now_utc")
    if not callable(consume_nonce):
        raise ValueError("durable nonce-consumption callback is required")
    blockers=[]
    expected={"package_sha256":package.package_sha256,"problem_id":package.problem_id,
      "statement_sha256":package.statement_sha256,"source_sha256":package.source_sha256,
      "project_manifest_sha256":package.project_manifest_sha256,
      "toolchain_manifest_sha256":package.toolchain_manifest_sha256,
      "environment_manifest_sha256":package.environment_manifest_sha256}
    for k,v in expected.items():
        if getattr(row,k)!=v: blockers.append("BINDING_MISMATCH:"+k)
    if row.issued_at_utc and _utc(row.issued_at_utc,"issued_at_utc")>now: blockers.append("ATTESTATION_NOT_YET_VALID")
    try: sig=bool(trusted_signature_verifier(row.key_id,canonical_bytes(row.unsigned_payload()),row.signature))
    except Exception: sig=False
    if not sig: blockers.append("SIGNATURE_INVALID")
    try: auth=bool(reviewer_authorizer(row.reviewer_id,row.organization_id,package.required_scope))
    except Exception: auth=False
    if not auth: blockers.append("REVIEWER_NOT_AUTHORIZED")
    if row.outcome=="REPRODUCED" and row.observed_result_sha256!=package.expected_result_sha256:
        blockers.append("OBSERVED_RESULT_DIGEST_MISMATCH")
    if sig and auth and not blockers:
        try:
            if not consume_nonce(row.reviewer_id,row.nonce): blockers.append("NONCE_REPLAYED_OR_UNAVAILABLE")
        except Exception: blockers.append("REPLAY_PROTECTION_UNAVAILABLE")
    accepted=not blockers
    return AttestationAssessment(row.attestation_id,accepted,tuple(blockers),row.organization_id,row.outcome,row.attestation_sha256)

def evaluate_reproduction(package:ReproductionPackage, attestations:Iterable[ReproductionAttestation], *,
        trusted_signature_verifier, reviewer_authorizer, now_utc:str,
        consume_nonce, minimum_independent_organizations:int=2):
    package.validate()
    if not callable(consume_nonce):
        raise ValueError("durable nonce-consumption callback is required")
    if isinstance(minimum_independent_organizations,bool) or not isinstance(minimum_independent_organizations,int) or minimum_independent_organizations<2: raise ValueError("minimum independent organizations must be at least two")
    rows=tuple(attestations)
    if len({x.attestation_id for x in rows})!=len(rows): raise ValueError("duplicate attestation IDs")
    assessments=tuple(assess_attestation(x,package,trusted_signature_verifier=trusted_signature_verifier,
        reviewer_authorizer=reviewer_authorizer,now_utc=now_utc,consume_nonce=consume_nonce) for x in rows)
    valid=[(a,r) for a,r in zip(assessments,rows) if a.accepted]
    orgs=tuple(sorted({r.organization_id for _,r in valid}))
    runners=tuple(sorted({r.runner_id for _,r in valid}))
    envs=tuple(sorted({r.environment_id for _,r in valid}))
    outcomes={r.outcome for _,r in valid}
    reproduced=sum(r.outcome=="REPRODUCED" for _,r in valid)
    not_reproduced=sum(r.outcome in {"NOT_REPRODUCED","FAILED"} for _,r in valid)
    inconclusive=sum(r.outcome=="INCONCLUSIVE" for _,r in valid)
    blockers=[]
    if len(orgs)<minimum_independent_organizations: blockers.append("INSUFFICIENT_AUTHENTICATED_INDEPENDENT_ORGANIZATIONS")
    if len(runners)<minimum_independent_organizations: blockers.append("INSUFFICIENT_DISTINCT_RUNNERS")
    if len(envs)<minimum_independent_organizations: blockers.append("INSUFFICIENT_DISTINCT_ENVIRONMENTS")
    if not valid: blockers.append("NO_AUTHENTICATED_ATTESTATIONS")
    if "REPRODUCED" in outcomes and ({"NOT_REPRODUCED","FAILED"}&outcomes): blockers.append("CROSS_INSTITUTION_REPRODUCTION_DISAGREEMENT")
    if inconclusive: blockers.append("INCONCLUSIVE_REPRODUCTION_EVIDENCE")
    if not_reproduced and not reproduced: decision="NOT_REPRODUCED"
    elif blockers: decision="REPRODUCTION_DISPUTED_OR_INCOMPLETE"
    elif reproduced==len(valid) and len(orgs)>=minimum_independent_organizations: decision="INDEPENDENT_REPRODUCTION_RECORDED_REQUIRES_EXTERNAL_PROOF_REVIEW"
    else: decision="REPRODUCTION_INCOMPLETE"
    payload={"package_sha256":package.package_sha256,"problem_id":package.problem_id,
      "assessments":[asdict(x) for x in assessments],"accepted_organization_ids":orgs,
      "accepted_runner_ids":runners,"accepted_environment_ids":envs,
      "reproduced_count":reproduced,"not_reproduced_count":not_reproduced,
      "inconclusive_count":inconclusive,"decision":decision,"blockers":blockers,
      "proof_validity":PROOF_VALIDITY,"theorem_resolution":THEOREM_RESOLUTION,"claim_state_mutated":False}
    report=ReproductionReport(package.package_sha256,package.problem_id,assessments,orgs,runners,envs,
      reproduced,not_reproduced,inconclusive,decision,tuple(blockers),digest(payload))
    validate_reproduction_report(report)
    return report

def validate_reproduction_report(report:ReproductionReport):
    if not isinstance(report,ReproductionReport): raise ValueError("ReproductionReport required")
    payload={k:v for k,v in asdict(report).items() if k!="report_sha256"}
    if digest(payload)!=report.report_sha256: raise ValueError("reproduction report digest mismatch")
    if (report.proof_validity,report.theorem_resolution,report.claim_state_mutated)!=(PROOF_VALIDITY,THEOREM_RESOLUTION,False): raise ValueError("proof state promotion forbidden")
    if len(report.accepted_organization_ids)!=len(set(report.accepted_organization_ids)): raise ValueError("duplicate accepted organizations")
    return True

@dataclass(frozen=True)
class SixProblemReproductionPortfolio:
    problem_ids:tuple[str,...]
    reports:tuple[ReproductionReport,...]
    missing_problem_ids:tuple[str,...]
    reproduced_problem_ids:tuple[str,...]
    disputed_problem_ids:tuple[str,...]
    decision:str
    portfolio_sha256:str
    proof_validity:str=PROOF_VALIDITY
    theorem_resolution:str=THEOREM_RESOLUTION
    claim_state_mutated:bool=False

def assess_six_problem_portfolio(reports:Iterable[ReproductionReport]):
    rows=tuple(reports)
    for r in rows: validate_reproduction_report(r)
    ids=[r.problem_id for r in rows]
    if len(ids)!=len(set(ids)): raise ValueError("duplicate problem dossier")
    if set(ids)-set(OPEN_PROBLEM_IDS): raise ValueError("unknown problem dossier")
    missing=tuple(x for x in OPEN_PROBLEM_IDS if x not in ids)
    reproduced=tuple(x for x in OPEN_PROBLEM_IDS if any(r.problem_id==x and r.decision.startswith("INDEPENDENT_REPRODUCTION_RECORDED") for r in rows))
    disputed=tuple(x for x in OPEN_PROBLEM_IDS if any(r.problem_id==x and ("DISPUTED" in r.decision or r.decision=="NOT_REPRODUCED") for r in rows))
    decision="SIX_PROBLEM_REPRODUCTION_RECORDED_REQUIRES_EXTERNAL_PROOF_REVIEW" if not missing and len(reproduced)==6 else "PORTFOLIO_INCOMPLETE_OR_DISPUTED"
    payload={"problem_ids":OPEN_PROBLEM_IDS,"reports":[asdict(x) for x in rows],"missing_problem_ids":missing,"reproduced_problem_ids":reproduced,"disputed_problem_ids":disputed,"decision":decision,"proof_validity":PROOF_VALIDITY,"theorem_resolution":THEOREM_RESOLUTION,"claim_state_mutated":False}
    return SixProblemReproductionPortfolio(OPEN_PROBLEM_IDS,rows,missing,reproduced,disputed,decision,digest(payload))

def validate_six_problem_portfolio(portfolio):
    if not isinstance(portfolio,SixProblemReproductionPortfolio): raise ValueError("portfolio type invalid")
    expected=assess_six_problem_portfolio(portfolio.reports)
    if expected!=portfolio: raise ValueError("portfolio digest or contents mismatch")
    if (portfolio.proof_validity,portfolio.theorem_resolution,portfolio.claim_state_mutated)!=(PROOF_VALIDITY,THEOREM_RESOLUTION,False): raise ValueError("proof state promotion forbidden")
    return True
