"""Track assumption review dependencies without certifying mathematical truth."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Assumption:
    id: str
    statement: str
    dependencies: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()
    reviewer: str = ""
    status: str = "PENDING"


def assess_assumptions(assumptions, required_ids):
    """Report recorded review readiness for the requested dependency closure.

    Acceptance is a caller-supplied review assertion, not a proof.
    """
    by_id = {}
    for a in assumptions:
        if not a.id.strip() or not a.statement.strip() or a.id in by_id:
            raise ValueError("missing or duplicate assumption identity")
        if a.status not in {"PENDING", "ACCEPTED", "REJECTED"}:
            raise ValueError("invalid assumption status")
        if any(not x.strip() for x in a.evidence):
            raise ValueError("empty evidence reference")
        if a.status != "PENDING" and not a.reviewer.strip():
            raise ValueError("reviewer required")
        if a.status == "ACCEPTED" and not a.evidence:
            raise ValueError("accepted assumption requires evidence references")
        by_id[a.id] = a
    if any(d not in by_id for a in assumptions for d in a.dependencies):
        raise ValueError("unknown dependency")
    if any(k not in by_id for k in required_ids):
        raise ValueError("unknown required assumption")
    visiting, visited, order = set(), set(), []

    def visit(k):
        if k in visiting:
            raise ValueError("assumption dependency cycle")
        if k in visited:
            return
        visiting.add(k)
        for d in sorted(by_id[k].dependencies):
            visit(d)
        visiting.remove(k)
        visited.add(k)
        order.append(k)

    # Validate the entire registry, including unrelated entries.
    for k in sorted(by_id):
        visit(k)
    closure = set()
    def include(k):
        if k not in closure:
            closure.add(k)
            for d in by_id[k].dependencies:
                include(d)
    for k in required_ids:
        include(k)
    ready, rows = set(), []
    for k in order:
        if k not in closure:
            continue
        a = by_id[k]
        blockers = sorted(d for d in a.dependencies if d not in ready)
        if a.status == "ACCEPTED" and not blockers:
            ready.add(k)
        rows.append({"id": k, "status": a.status, "blocked_by": blockers,
                     "review_ready": k in ready, "evidence": list(a.evidence)})
    return {"schema": "imia.assumption-review.v1", "assumptions": rows,
            "all_required_reviewed": all(k in ready for k in required_ids),
            "proof_validity": "NOT_ASSESSED"}
