"""Explicit, bounded bridge from evidence assessments to TECT-X."""
from imia.evidence_assessment import assess


def record_assessment(controller, claim_id, author, records, assessments,
                      decision, reviewer, rationale):
    """Recompute assessment and record an explicit review decision.

    Caller supplies identity and evidence; this does not authenticate either.
    A supported decision requires a supported assessment. No reproduction
    transition is available through this bridge.
    """
    if not isinstance(reviewer, str) or not reviewer.strip():
        raise ValueError("reviewer required")
    if reviewer.strip() == author.strip():
        raise ValueError("independent reviewer required")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError("rationale required")
    if decision not in {"supported", "inconclusive", "rejected"}:
        raise ValueError("invalid review decision")
    if controller.claim(claim_id)["status"] != "under_review":
        raise ValueError("claim must be under review")
    result = assess(claim_id, author, records, assessments)
    if decision == "supported" and result.status != "supported":
        raise ValueError("assessment does not support promotion")
    refs = tuple(eid for eid, digest in result.evidence_digests)
    controller.transition(claim_id, decision, reviewer, rationale, refs)
    return result
