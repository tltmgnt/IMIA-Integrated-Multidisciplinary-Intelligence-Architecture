"""Conservative readiness assessment, not mathematical proof certification."""
from imia.assumption_review import assess_assumptions
from imia.semantic_alignment import assess
from imia.unified_evidence_registry import replay


def readiness(items, candidates, alignments, assumptions, obligation_id,
              candidate_id, evidence_record=None):
    """Assess one bound candidate. All input review assertions are caller supplied."""
    items, candidates = list(items), list(candidates)
    alignments, assumptions = list(alignments), list(assumptions)
    alignment_report = assess(items, candidates, alignments)
    obligations = {o.id: o for o in items}
    reviews = {c.candidate_id: c for c in candidates}
    if obligation_id not in obligations or candidate_id not in reviews:
        raise ValueError("unknown obligation or candidate")
    o, c = obligations[obligation_id], reviews[candidate_id]
    if o.problem_id != c.problem_id:
        raise ValueError("problem mismatch")
    matches = [a for a in alignment_report["alignments"]
               if a["obligation_id"] == obligation_id and a["candidate_id"] == candidate_id]
    a = matches[0] if matches else None
    blockers = []
    if c.status not in {"PROPOSED", "UNDER_REVIEW"}:
        blockers.append("CANDIDATE_REVIEW_STATUS")
    if c.counterexamples:
        blockers.append("OUTSTANDING_COUNTEREXAMPLES")
    if not a or a["review_status"] != "ACCEPTED":
        blockers.append("ALIGNMENT_NOT_ACCEPTED")
    # Assumption IDs in an alignment are references, not free-form assertions.
    required = a["assumptions"] if a else []
    assumption_report = assess_assumptions(assumptions, required)
    if not assumption_report["all_required_reviewed"]:
        blockers.append("ASSUMPTIONS_NOT_REVIEW_READY")
    # Registry deliberately cannot mark dependencies verified in this workflow.
    if o.dependencies:
        blockers.append("UNRESOLVED_OBLIGATION_DEPENDENCIES")
    replay_result = None
    if evidence_record is None:
        blockers.append("EVIDENCE_MISSING")
    else:
        replay_result = replay(c, evidence_record)
        if not replay_result["matches"]:
            blockers.append("EVIDENCE_REPLAY_MISMATCH")
    return {"schema": "imia.proof-readiness.v1",
            "obligation_id": obligation_id, "candidate_id": candidate_id,
            "source_sha256": o.source_sha256,
            "decision": "BLOCKED" if blockers else "READY_FOR_INDEPENDENT_REVIEW",
            "blockers": sorted(blockers), "alignment": a,
            "assumption_review": assumption_report, "replay": replay_result,
            "obligation_state": o.state.value, "proof_validity": "NOT_ASSESSED"}
