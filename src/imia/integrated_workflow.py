"""Bounded integration of proposal review and TECT-X scientific memory."""
from dataclasses import dataclass
from imia.agent_runtime import RunResult
from imia.evidence import EvidenceRecord
from imia.review_gate import ReviewDecision, evaluate_run
from imia.tect_controller import Controller


@dataclass(frozen=True)
class ReproductionRecord:
    record_id: str
    claim_id: str
    investigator: str
    method: str
    evidence_ids: tuple[str, ...]
    outcome: str


def integrate(run: RunResult, evidence: tuple[EvidenceRecord, ...],
              reviews: tuple[ReviewDecision, ...], actor: str) -> Controller:
    """Build a fresh controller; no model output can promote a claim by itself."""
    if not run.completed or not actor.strip():
        raise ValueError("completed run and actor required")
    ids = set()
    for record in evidence:
        if record.validate() or record.evidence_id in ids:
            raise ValueError("invalid or duplicate evidence")
        ids.add(record.evidence_id)
    evaluate_run(run, ids, reviews)
    by_index = {r.proposal_index: r for r in reviews}
    controller = Controller()
    for i, proposal in enumerate(run.proposals):
        claim_id = f"proposal-{i}"
        controller.propose(claim_id, proposal.statement, actor)
        review = by_index.get(i)
        if review is not None:
            controller.transition(claim_id, "under_review", review.reviewer,
                                  review.rationale)
            controller.transition(claim_id, "supported" if review.supports else "rejected",
                                  review.reviewer, review.rationale, review.evidence_refs)
    return controller


def record_reproduction(controller: Controller, record: ReproductionRecord,
                        registered_ids: set[str]) -> None:
    """Record a reported successful repeat, not independently verify it."""
    if not all(isinstance(v, str) and v.strip() for v in
               (record.record_id, record.claim_id, record.investigator, record.method)):
        raise ValueError("reproduction metadata required")
    if record.outcome != "successful":
        raise ValueError("only successful reproduction can promote a claim")
    if not record.evidence_ids or not set(record.evidence_ids) <= registered_ids:
        raise ValueError("registered reproduction evidence required")
    controller.transition(record.claim_id, "reproduced", record.investigator,
                          record.method, record.evidence_ids, record.record_id)
