"""Deterministic, review-gated bridge from proposals to claim records.

Evidence membership is not evidence quality. No automatic scientific acceptance.
"""
from dataclasses import dataclass, asdict
import json

from imia.agent_runtime import RunResult
from imia.verification import ClaimRecord


@dataclass(frozen=True)
class ReviewDecision:
    proposal_index: int
    reviewer: str
    rationale: str
    evidence_refs: tuple[str, ...]
    supports: bool


@dataclass(frozen=True)
class GateResult:
    claims: tuple[dict, ...]
    completed: bool

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)


def evaluate_run(run: RunResult, registered_ids: set[str],
                 reviews: tuple[ReviewDecision, ...] = ()) -> GateResult:
    """Record explicit human review decisions; never infer support from a model.

    Reviews must refer to a completed run and unique proposal indices. A positive
    review requires registered evidence also cited by the proposal. A negative
    review records rejection. No reproduction status is granted by this bridge.
    """
    if reviews and not run.completed:
        raise ValueError("cannot review an incomplete run")
    by_index = {}
    for review in reviews:
        i = review.proposal_index
        if type(i) is not int or not 0 <= i < len(run.proposals) or i in by_index:
            raise ValueError("invalid or duplicate review index")
        if not review.reviewer.strip() or not review.rationale.strip():
            raise ValueError("reviewer and rationale required")
        if type(review.supports) is not bool:
            raise ValueError("supports must be boolean")
        refs = review.evidence_refs
        if len(set(refs)) != len(refs) or not set(refs) <= registered_ids:
            raise ValueError("invalid review evidence")
        if review.supports and (not refs or not set(refs) <= set(run.proposals[i].evidence_ids)):
            raise ValueError("support requires registered proposal evidence")
        by_index[i] = review
    claims = []
    for i, proposal in enumerate(run.proposals):
        if not set(proposal.evidence_ids) <= registered_ids:
            raise ValueError("unregistered proposal evidence")
        claim = ClaimRecord(f"proposal-{i}", proposal.statement)
        review = by_index.get(i)
        if review:
            claim.transition("under_review", reviewer=review.reviewer, rationale=review.rationale)
            claim.transition("supported" if review.supports else "rejected",
                             evidence_refs=list(review.evidence_refs),
                             reviewer=review.reviewer, rationale=review.rationale)
        claims.append(claim.to_dict())
    return GateResult(tuple(claims), run.completed)
