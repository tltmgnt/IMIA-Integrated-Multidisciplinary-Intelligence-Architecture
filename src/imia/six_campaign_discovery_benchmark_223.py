"""Milestone 223: six-campaign discovery quality benchmark."""
from __future__ import annotations
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable
from imia.six_problem_evidence_dashboard_215 import MILLENNIUM_PROBLEMS
from imia.discovery_quality_assurance_222 import DiscoveryQualityPortfolio, validate_quality_portfolio

@dataclass(frozen=True)
class CampaignDiscoveryMetrics:
    problem_id: str
    dossier_submitted: bool
    hypothesis_count: int
    reviewed_count: int
    pending_count: int
    distinct_candidate_count: int
    restatement_count: int
    unknown_novelty_count: int
    falsifiable_review_count: int
    causal_supported_count: int
    analogy_only_count: int
    accepted_for_test_count: int
    rejected_or_deferred_count: int
    review_coverage_percent: float
    novelty_resolution_percent: float
    falsifiability_percent: float
    gate_pass_rate_percent: float
    status: str

@dataclass(frozen=True)
class SixCampaignDiscoveryBenchmark:
    campaign_metrics: tuple[CampaignDiscoveryMetrics, ...]
    campaign_count: int
    dossier_count: int
    campaigns_with_dossiers: int
    total_hypotheses: int
    total_reviewed: int
    total_pending: int
    total_accepted_for_test: int
    overall_review_coverage_percent: float
    overall_novelty_resolution_percent: float
    overall_falsifiability_percent: float
    complete_campaign_coverage: bool
    benchmark_interpretation: str
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    benchmark_sha256: str

def _jsonable(value: object) -> object:
    if hasattr(value,"__dataclass_fields__"):
        return _jsonable(asdict(value))
    if isinstance(value,(tuple,list)):
        return [_jsonable(item) for item in value]
    if isinstance(value,dict):
        return {str(key):_jsonable(item) for key,item in value.items()}
    return value

def _digest(value: object) -> str:
    raw=json.dumps(_jsonable(value),sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def _pct(numerator: int, denominator: int) -> float:
    return round(100.0*numerator/denominator,2) if denominator else 0.0

def build_six_campaign_benchmark(
    dossiers: Iterable[tuple[str, DiscoveryQualityPortfolio]],
    *, expected_problem_ids: tuple[str, ...] = MILLENNIUM_PROBLEMS,
) -> SixCampaignDiscoveryBenchmark:
    if not isinstance(expected_problem_ids,tuple) or not expected_problem_ids:
        raise ValueError("expected_problem_ids must be a non-empty tuple")
    if len(set(expected_problem_ids))!=len(expected_problem_ids):
        raise ValueError("duplicate expected campaign")
    if any(p not in MILLENNIUM_PROBLEMS for p in expected_problem_ids):
        raise ValueError("unsupported Millennium Problem campaign")
    rows=tuple(dossiers)
    by_problem: dict[str,DiscoveryQualityPortfolio]={}
    for problem_id, portfolio in rows:
        if problem_id not in expected_problem_ids:
            raise ValueError("dossier campaign outside expected campaign set")
        if problem_id in by_problem:
            raise ValueError("duplicate campaign dossier")
        validate_quality_portfolio(portfolio)
        if any(d.target_problem_id!=problem_id for d in portfolio.directions):
            raise ValueError("dossier contains a direction for another campaign")
        by_problem[problem_id]=portfolio
    metrics=[]
    for problem_id in expected_problem_ids:
        portfolio=by_problem.get(problem_id)
        if portfolio is None:
            metrics.append(CampaignDiscoveryMetrics(problem_id,False,0,0,0,0,0,0,0,0,0,0,0,0.0,0.0,0.0,0.0,"NO_DOSSIER"))
            continue
        reviews=portfolio.reviews
        directions=portfolio.directions
        count=len(directions)
        reviewed=len(reviews)
        distinct=sum(r.novelty_status=="DISTINCT_CANDIDATE" for r in reviews)
        restatement=sum(r.novelty_status=="RESTATEMENT" for r in reviews)
        unknown=sum(r.novelty_status=="UNKNOWN" for r in reviews)
        falsifiable=sum(r.falsifiable for r in reviews)
        causal=sum(r.causal_status=="SUPPORTED_RELATION" and bool(r.causal_evidence_refs) for r in reviews)
        analogy=sum(r.causal_status=="ANALOGY_ONLY" for r in reviews)
        accepted=len(portfolio.accepted_for_test_ids)
        rejected=len(portfolio.rejected_or_deferred_ids)
        novelty_resolved=distinct+restatement
        status="REVIEWED" if reviewed==count and count else ("PARTIALLY_REVIEWED" if reviewed else "AWAITING_REVIEW")
        metrics.append(CampaignDiscoveryMetrics(problem_id,True,count,reviewed,len(portfolio.pending_hypothesis_ids),distinct,restatement,unknown,
            falsifiable,causal,analogy,accepted,rejected,_pct(reviewed,count),_pct(novelty_resolved,reviewed),
            _pct(falsifiable,reviewed),_pct(accepted,reviewed),status))
    total_h=sum(m.hypothesis_count for m in metrics)
    total_r=sum(m.reviewed_count for m in metrics)
    total_p=sum(m.pending_count for m in metrics)
    total_a=sum(m.accepted_for_test_count for m in metrics)
    distinct=sum(m.distinct_candidate_count for m in metrics)
    restatement=sum(m.restatement_count for m in metrics)
    falsifiable=sum(m.falsifiable_review_count for m in metrics)
    dossier_count=len(by_problem)
    payload=dict(campaign_metrics=tuple(metrics),campaign_count=len(expected_problem_ids),dossier_count=dossier_count,
        campaigns_with_dossiers=dossier_count,total_hypotheses=total_h,total_reviewed=total_r,total_pending=total_p,
        total_accepted_for_test=total_a,overall_review_coverage_percent=_pct(total_r,total_h),
        overall_novelty_resolution_percent=_pct(distinct+restatement,total_r),
        overall_falsifiability_percent=_pct(falsifiable,total_r),complete_campaign_coverage=dossier_count==len(expected_problem_ids),
        benchmark_interpretation="Coverage and review-process benchmark only; not a measure of theorem truth, mathematical novelty, or proof progress.",
        proof_validity="NOT_VERIFIED",theorem_resolution="NOT_ASSESSED",claim_state_mutated=False)
    return SixCampaignDiscoveryBenchmark(**payload,benchmark_sha256=_digest(payload))

def validate_six_campaign_benchmark(report: SixCampaignDiscoveryBenchmark) -> bool:
    if not isinstance(report,SixCampaignDiscoveryBenchmark):
        raise ValueError("SixCampaignDiscoveryBenchmark required")
    if (report.proof_validity,report.theorem_resolution,report.claim_state_mutated)!=("NOT_VERIFIED","NOT_ASSESSED",False):
        raise ValueError("benchmark cannot promote proof or theorem state")
    payload={k:v for k,v in asdict(report).items() if k!="benchmark_sha256"}
    if _digest(payload)!=report.benchmark_sha256:
        raise ValueError("benchmark digest mismatch")
    if len(report.campaign_metrics)!=report.campaign_count:
        raise ValueError("campaign metric count mismatch")
    if sum(m.hypothesis_count for m in report.campaign_metrics)!=report.total_hypotheses:
        raise ValueError("hypothesis aggregate mismatch")
    return True