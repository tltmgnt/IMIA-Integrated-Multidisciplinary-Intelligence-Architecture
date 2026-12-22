"""Milestone 222: quality gates for Milestone 221 discovery candidates."""
from __future__ import annotations
from dataclasses import asdict, dataclass
import hashlib, json
from typing import Iterable
from imia.cross_problem_discovery_intelligence_221 import DiscoveryPortfolio, ResearchHypothesis, validate_discovery_portfolio

NOVELTY_STATES = frozenset({"DISTINCT_CANDIDATE", "RESTATEMENT", "UNKNOWN"})
CAUSAL_STATES = frozenset({"SUPPORTED_RELATION", "ANALOGY_ONLY", "REJECTED", "NOT_APPLICABLE"})
REVIEW_DECISIONS = frozenset({"ACCEPT_FOR_TEST", "REVISE", "REJECT", "DEFER"})

def _nonempty(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")

def _jsonable(value: object) -> object:
    if hasattr(value, "__dataclass_fields__"): return _jsonable(asdict(value))
    if isinstance(value, (tuple, list)): return [_jsonable(x) for x in value]
    if isinstance(value, dict): return {str(k): _jsonable(v) for k, v in value.items()}
    return value

def _digest(value: object) -> str:
    raw = json.dumps(_jsonable(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

@dataclass(frozen=True)
class HypothesisReview:
    hypothesis_id: str
    source_portfolio_sha256: str
    reviewer_ref: str
    review_rationale: str
    novelty_status: str
    prior_artifact_refs: tuple[str, ...]
    comparison_method: str
    mathematical_coherence: int
    falsifiable: bool
    falsifiable_prediction: str
    counterexample_search_protocol: str
    causal_status: str
    causal_evidence_refs: tuple[str, ...]
    temporal_phase: str
    previous_phase: str
    parent_review_digest: str
    decision: str

    def validate(self) -> "HypothesisReview":
        for field in ("hypothesis_id","source_portfolio_sha256","reviewer_ref","review_rationale","comparison_method","falsifiable_prediction","counterexample_search_protocol","temporal_phase","previous_phase"):
            _nonempty(getattr(self, field), field)
        for field in ("prior_artifact_refs","causal_evidence_refs"):
            value = getattr(self, field)
            if not isinstance(value, tuple) or any(not isinstance(x,str) or not x.strip() for x in value):
                raise ValueError(f"{field} must be a tuple of non-empty strings")
        if self.novelty_status not in NOVELTY_STATES: raise ValueError("unsupported novelty_status")
        if self.causal_status not in CAUSAL_STATES: raise ValueError("unsupported causal_status")
        if self.decision not in REVIEW_DECISIONS: raise ValueError("unsupported researcher decision")
        if isinstance(self.mathematical_coherence,bool) or not isinstance(self.mathematical_coherence,int) or not 0 <= self.mathematical_coherence <= 5:
            raise ValueError("mathematical_coherence must be an integer in [0, 5]")
        if not isinstance(self.falsifiable,bool): raise ValueError("falsifiable must be boolean")
        if self.novelty_status == "DISTINCT_CANDIDATE" and not self.prior_artifact_refs:
            raise ValueError("distinct-candidate novelty requires prior-art comparison references")
        if self.novelty_status == "UNKNOWN" and self.decision == "ACCEPT_FOR_TEST":
            raise ValueError("unknown novelty cannot be accepted for testing")
        if self.novelty_status == "RESTATEMENT" and self.decision == "ACCEPT_FOR_TEST":
            raise ValueError("a restatement cannot be accepted as a novel research direction")
        if self.decision == "ACCEPT_FOR_TEST":
            if not self.falsifiable or not self.falsifiable_prediction.strip(): raise ValueError("test acceptance requires a falsifiable prediction")
            if not self.counterexample_search_protocol.strip(): raise ValueError("test acceptance requires a counterexample-search protocol")
            if self.mathematical_coherence < 3: raise ValueError("test acceptance requires coherence rating >= 3")
            if self.causal_status == "SUPPORTED_RELATION" and not self.causal_evidence_refs:
                raise ValueError("supported causal relation requires evidence references")
            if self.causal_status in {"ANALOGY_ONLY","REJECTED"}: raise ValueError("analogy-only or rejected relation cannot pass the test gate")
        if self.parent_review_digest and (len(self.parent_review_digest)!=64 or any(c not in "0123456789abcdef" for c in self.parent_review_digest)):
            raise ValueError("parent_review_digest must be a lowercase SHA-256 digest")
        return self

@dataclass(frozen=True)
class PrioritizedResearchDirection:
    hypothesis_id: str
    target_problem_id: str
    decision: str
    novelty_status: str
    causal_status: str
    priority_score: int
    eligible_for_experiment: bool
    reasons: tuple[str, ...]

@dataclass(frozen=True)
class DiscoveryQualityPortfolio:
    source_portfolio_sha256: str
    reviews: tuple[HypothesisReview, ...]
    directions: tuple[PrioritizedResearchDirection, ...]
    pending_hypothesis_ids: tuple[str, ...]
    accepted_for_test_ids: tuple[str, ...]
    rejected_or_deferred_ids: tuple[str, ...]
    score_semantics: str
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    portfolio_sha256: str

def _score(review: HypothesisReview, hypothesis: ResearchHypothesis) -> int:
    # Coherence 25, novelty 25, falsifiability 20, causal grounding 15, evidence 15.
    return (review.mathematical_coherence*5
        + {"DISTINCT_CANDIDATE":25,"UNKNOWN":5,"RESTATEMENT":0}[review.novelty_status]
        + (20 if review.falsifiable and review.falsifiable_prediction.strip() else 0)
        + {"SUPPORTED_RELATION":15,"NOT_APPLICABLE":10,"ANALOGY_ONLY":3,"REJECTED":0}[review.causal_status]
        + min(10,2*len(hypothesis.supporting_evidence_refs))
        + (5 if hypothesis.counterexample_refs or hypothesis.contradicting_evidence_refs else 2))

def evaluate_discovery_portfolio(discovery: DiscoveryPortfolio, reviews: Iterable[HypothesisReview]) -> DiscoveryQualityPortfolio:
    validate_discovery_portfolio(discovery)
    review_rows = tuple(reviews)
    by_id = {h.hypothesis_id:h for h in discovery.hypotheses}
    seen: set[str] = set()
    directions: list[PrioritizedResearchDirection] = []
    for review in review_rows:
        review.validate()
        if review.hypothesis_id in seen: raise ValueError("duplicate hypothesis review")
        seen.add(review.hypothesis_id)
        hypothesis = by_id.get(review.hypothesis_id)
        if hypothesis is None: raise ValueError("review references unknown hypothesis")
        if review.source_portfolio_sha256 != discovery.portfolio_sha256: raise ValueError("review source portfolio digest mismatch")
        if review.temporal_phase == review.previous_phase and review.parent_review_digest:
            raise ValueError("changed review digest requires a changed temporal phase")
        directions.append(PrioritizedResearchDirection(
            hypothesis.hypothesis_id,hypothesis.target_problem_id,review.decision,
            review.novelty_status,review.causal_status,_score(review,hypothesis),
            review.decision=="ACCEPT_FOR_TEST",
            (f"coherence={review.mathematical_coherence}/5",f"novelty={review.novelty_status}",f"causal={review.causal_status}","heuristic score; not a truth estimate")))
    directions.sort(key=lambda x:(-x.priority_score,x.hypothesis_id))
    pending = tuple(hid for hid in by_id if hid not in seen)
    accepted = tuple(x.hypothesis_id for x in directions if x.eligible_for_experiment)
    rejected = tuple(x.hypothesis_id for x in directions if x.decision in {"REJECT","DEFER"})
    fields = dict(source_portfolio_sha256=discovery.portfolio_sha256,reviews=review_rows,directions=tuple(directions),
        pending_hypothesis_ids=pending,accepted_for_test_ids=accepted,rejected_or_deferred_ids=rejected,
        score_semantics="0-100 deterministic rubric for prioritization only; not probability, proof, or automated novelty detection",
        proof_validity="NOT_VERIFIED",theorem_resolution="NOT_ASSESSED",claim_state_mutated=False)
    return DiscoveryQualityPortfolio(**fields,portfolio_sha256=_digest(fields))

def validate_quality_portfolio(portfolio: DiscoveryQualityPortfolio) -> bool:
    if not isinstance(portfolio,DiscoveryQualityPortfolio): raise ValueError("DiscoveryQualityPortfolio required")
    for review in portfolio.reviews: review.validate()
    if len({r.hypothesis_id for r in portfolio.reviews}) != len(portfolio.reviews): raise ValueError("duplicate hypothesis review")
    if (portfolio.proof_validity,portfolio.theorem_resolution,portfolio.claim_state_mutated) != ("NOT_VERIFIED","NOT_ASSESSED",False):
        raise ValueError("quality review cannot promote proof or theorem state")
    fields = {k:v for k,v in asdict(portfolio).items() if k!="portfolio_sha256"}
    if _digest(fields)!=portfolio.portfolio_sha256: raise ValueError("quality portfolio digest mismatch")
    return True
