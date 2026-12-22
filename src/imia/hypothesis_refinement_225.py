"""Milestone 225: human-authored counterexample-driven hypothesis refinement."""
from __future__ import annotations
from dataclasses import asdict, dataclass
import hashlib, json
from typing import Iterable

from imia.cross_problem_discovery_intelligence_221 import DiscoveryPortfolio, validate_discovery_portfolio
from imia.independent_hypothesis_challenge_224 import (
    IndependentChallengePortfolio, validate_independent_challenge_portfolio,
)

REFINEMENT_DECISIONS = frozenset({"REVISE", "WITHDRAW", "RETEST", "DEFER"})

def _jsonable(value: object) -> object:
    if hasattr(value, "__dataclass_fields__"): return _jsonable(asdict(value))
    if isinstance(value, (tuple, list)): return [_jsonable(x) for x in value]
    if isinstance(value, dict): return {str(k): _jsonable(v) for k, v in value.items()}
    return value

def _digest(value: object) -> str:
    raw=json.dumps(_jsonable(value),sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def _nonempty(value: str, name: str) -> None:
    if not isinstance(value,str) or not value.strip(): raise ValueError(f"{name} must be a non-empty string")

def _refs(value: tuple[str,...], name: str, required: bool=False) -> None:
    if not isinstance(value,tuple) or any(not isinstance(x,str) or not x.strip() for x in value):
        raise ValueError(f"{name} must be a tuple of non-empty strings")
    if required and not value: raise ValueError(f"{name} must not be empty")

@dataclass(frozen=True)
class HypothesisRefinementSubmission:
    hypothesis_id: str
    decision: str
    revised_statement: str
    revised_scope: str
    revised_assumptions: tuple[str,...]
    retained_counterexample_refs: tuple[str,...]
    resolved_failure_refs: tuple[str,...]
    refinement_rationale: str
    next_discriminating_test: str
    researcher_ref: str
    evidence_refs: tuple[str,...]

    def validate(self) -> "HypothesisRefinementSubmission":
        for name in ("hypothesis_id","revised_statement","revised_scope","refinement_rationale",
                     "next_discriminating_test","researcher_ref"):
            _nonempty(getattr(self,name),name)
        for name in ("revised_assumptions","retained_counterexample_refs","resolved_failure_refs","evidence_refs"):
            _refs(getattr(self,name),name)
        if self.decision not in REFINEMENT_DECISIONS: raise ValueError("unsupported refinement decision")
        if self.decision in {"REVISE","RETEST"} and not self.evidence_refs:
            raise ValueError("revision or retest requires evidence references")
        if self.decision=="WITHDRAW" and not self.refinement_rationale.strip():
            raise ValueError("withdrawal requires rationale")
        return self

@dataclass(frozen=True)
class RefinementAssessment:
    hypothesis_id: str
    target_problem_id: str
    challenge_outcome: str
    decision: str
    status: str
    blockers: tuple[str,...]
    remediation_tasks: tuple[str,...]
    revised_statement: str
    revised_scope: str
    retained_counterexample_refs: tuple[str,...]
    resolved_failure_refs: tuple[str,...]
    next_discriminating_test: str
    researcher_ref: str
    interpretation: str

@dataclass(frozen=True)
class HypothesisRefinementPortfolio:
    source_discovery_sha256: str
    source_challenge_sha256: str
    assessments: tuple[RefinementAssessment,...]
    revision_required_ids: tuple[str,...]
    revised_ids: tuple[str,...]
    withdrawn_ids: tuple[str,...]
    deferred_ids: tuple[str,...]
    missing_refinement_ids: tuple[str,...]
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    portfolio_sha256: str

def build_hypothesis_refinement_portfolio(
    discovery: DiscoveryPortfolio,
    challenge: IndependentChallengePortfolio,
    submissions: Iterable[HypothesisRefinementSubmission],
) -> HypothesisRefinementPortfolio:
    validate_discovery_portfolio(discovery)
    validate_independent_challenge_portfolio(challenge)
    if challenge.source_discovery_sha256 != discovery.portfolio_sha256:
        raise ValueError("challenge portfolio does not match discovery source")
    hypotheses={h.hypothesis_id:h for h in discovery.hypotheses}
    challenged={a.hypothesis_id:a for a in challenge.assessments}
    required={hid for hid,a in challenged.items() if a.outcome in {
        "COUNTEREXAMPLE_FOUND","ASSUMPTION_FAILURE","INCONCLUSIVE","BLOCKED"}}
    rows=tuple(submissions)
    seen=set()
    assessments=[]
    for submission in rows:
        submission.validate()
        hid=submission.hypothesis_id
        if hid in seen: raise ValueError("duplicate refinement submission")
        seen.add(hid)
        if hid not in challenged: raise ValueError("refinement must reference a challenged hypothesis")
        challenge_row=challenged[hid]
        hypothesis=hypotheses.get(hid)
        if hypothesis is None: raise ValueError("source hypothesis is missing")
        blockers=[]
        if challenge_row.outcome=="COUNTEREXAMPLE_FOUND":
            if not set(challenge_row.counterexample_refs).issubset(set(submission.retained_counterexample_refs)):
                blockers.append("COUNTEREXAMPLE_NOT_RETAINED")
            if submission.decision=="REVISE" and not submission.revised_scope.strip():
                blockers.append("REVISED_SCOPE_MISSING")
        if challenge_row.outcome=="ASSUMPTION_FAILURE":
            if not set(challenge_row.assumption_failure_refs).issubset(set(submission.resolved_failure_refs)):
                blockers.append("ASSUMPTION_FAILURE_NOT_ADDRESSED")
            if submission.decision=="REVISE" and not submission.revised_assumptions:
                blockers.append("REVISED_ASSUMPTIONS_MISSING")
        if challenge_row.outcome=="BLOCKED" and submission.decision in {"REVISE","RETEST"}:
            blockers.append("UPSTREAM_CHALLENGE_BLOCKER_MUST_BE_CLEARED_FIRST")
        if submission.decision=="DEFER":
            status="DEFERRED"
        elif submission.decision=="WITHDRAW":
            status="WITHDRAWN"
        elif blockers:
            status="BLOCKED"
        elif submission.decision=="REVISE":
            status="REVISED_PENDING_RECHALLENGE"
        else:
            status="RETEST_PROPOSED"
        remediation=tuple(f"Provide new evidence and resolve {b}." for b in blockers)
        interpretation={
            "DEFERRED":"Researcher deferred further work; no claim is made.",
            "WITHDRAWN":"Researcher withdrew this candidate; the original record remains preserved.",
            "BLOCKED":"Refinement did not satisfy required counterexample or assumption handling.",
            "REVISED_PENDING_RECHALLENGE":"Human-authored revision recorded; it must undergo a fresh independent challenge.",
            "RETEST_PROPOSED":"A new discriminating test was proposed; execution and review remain outstanding.",
        }[status]
        assessments.append(RefinementAssessment(
            hid,hypothesis.target_problem_id,challenge_row.outcome,submission.decision,status,
            tuple(blockers),remediation,submission.revised_statement,submission.revised_scope,
            submission.retained_counterexample_refs,submission.resolved_failure_refs,
            submission.next_discriminating_test,submission.researcher_ref,interpretation))
    missing=tuple(sorted(required-seen))
    fields=dict(
        source_discovery_sha256=discovery.portfolio_sha256,
        source_challenge_sha256=challenge.portfolio_sha256,
        assessments=tuple(assessments),
        revision_required_ids=tuple(sorted(required)),
        revised_ids=tuple(a.hypothesis_id for a in assessments if a.status=="REVISED_PENDING_RECHALLENGE"),
        withdrawn_ids=tuple(a.hypothesis_id for a in assessments if a.status=="WITHDRAWN"),
        deferred_ids=tuple(a.hypothesis_id for a in assessments if a.status=="DEFERRED"),
        missing_refinement_ids=missing,
        proof_validity="NOT_VERIFIED",theorem_resolution="NOT_ASSESSED",claim_state_mutated=False)
    return HypothesisRefinementPortfolio(**fields,portfolio_sha256=_digest(fields))

def validate_hypothesis_refinement_portfolio(portfolio: HypothesisRefinementPortfolio) -> bool:
    if not isinstance(portfolio,HypothesisRefinementPortfolio): raise ValueError("HypothesisRefinementPortfolio required")
    if (portfolio.proof_validity,portfolio.theorem_resolution,portfolio.claim_state_mutated)!=("NOT_VERIFIED","NOT_ASSESSED",False):
        raise ValueError("refinement cannot promote theorem or proof state")
    ids=[a.hypothesis_id for a in portfolio.assessments]
    if len(ids)!=len(set(ids)): raise ValueError("duplicate refinement assessment")
    payload={k:v for k,v in asdict(portfolio).items() if k!="portfolio_sha256"}
    if _digest(payload)!=portfolio.portfolio_sha256: raise ValueError("refinement portfolio digest mismatch")
    return True
