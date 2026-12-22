"""Record reviewed statement-to-obligation relationships, not proof certificates."""
from dataclasses import dataclass
from imia.proof_obligations import validate_registry


@dataclass(frozen=True)
class Alignment:
    obligation_id: str
    candidate_id: str
    obligation_statement: str
    candidate_statement: str
    source_sha256: str
    assumptions: tuple[str, ...]
    scope: str
    justification: str
    reviewer: str = ""
    review_status: str = "PENDING"


def assess(items, candidates, alignments):
    """Validate bindings and report review status without changing any state."""
    validate_registry(items)
    obligations = {o.id: o for o in items}
    reviews = {c.candidate_id: c for c in candidates}
    if len(reviews) != len(candidates):
        raise ValueError("duplicate candidate")
    seen, rows = set(), []
    for a in alignments:
        key = (a.obligation_id, a.candidate_id)
        if key in seen:
            raise ValueError("duplicate alignment")
        seen.add(key)
        if a.obligation_id not in obligations or a.candidate_id not in reviews:
            raise ValueError("unknown alignment identity")
        o, c = obligations[a.obligation_id], reviews[a.candidate_id]
        if (o.problem_id != c.problem_id or o.statement != a.obligation_statement
                or c.statement != a.candidate_statement or o.source_sha256 != a.source_sha256):
            raise ValueError("alignment binding mismatch")
        if not a.scope.strip() or not a.justification.strip() or any(not x.strip() for x in a.assumptions):
            raise ValueError("missing scope, justification or empty assumption")
        if a.review_status not in {"PENDING", "ACCEPTED", "REJECTED"}:
            raise ValueError("invalid review status")
        if a.review_status != "PENDING" and not a.reviewer.strip():
            raise ValueError("reviewer required")
        rows.append({"obligation_id": o.id, "candidate_id": c.candidate_id,
                     "review_status": a.review_status, "reviewer": a.reviewer,
                     "assumptions": list(a.assumptions), "scope": a.scope,
                     "justification": a.justification,
                     "proof_validity": "NOT_ASSESSED",
                     "obligation_state": o.state.value})
    return {"schema": "imia.semantic-alignment.v1",
            "alignments": sorted(rows, key=lambda x: (x["obligation_id"], x["candidate_id"])),
            "proof_validity": "NOT_ASSESSED"}
