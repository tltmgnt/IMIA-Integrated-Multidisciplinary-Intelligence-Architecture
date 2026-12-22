"""Bounded evidence orchestration; explicit mappings are not proof discharge."""
from imia.proof_obligations import State, validate_registry
from imia.unified_evidence_registry import execute, replay


def orchestrate(items, candidates, assignments):
    """Run explicit obligation-to-candidate manifests in dependency order.

    assignments maps obligation IDs to (Review, manifest) pairs. Dependencies
    remain unresolved unless independently reviewed outside this workflow.
    """
    validate_registry(items)
    by_id = {item.id: item for item in items}
    if set(assignments) - set(by_id):
        raise ValueError("unknown obligation assignment")
    reviews = {}
    for candidate in candidates:
        if candidate.candidate_id in reviews:
            raise ValueError("duplicate candidate")
        reviews[candidate.candidate_id] = candidate
    for oid, (cid, manifest) in assignments.items():
        if cid not in reviews or manifest.get("candidate_id") != cid:
            raise ValueError("unknown or mismatched candidate")
        if reviews[cid].problem_id != by_id[oid].problem_id:
            raise ValueError("problem mismatch")
    results = []
    for oid in sorted(by_id):
        item = by_id[oid]
        row = {"obligation_id": oid, "state": item.state.value,
               "source_sha256": item.source_sha256,
               "dependencies": sorted(item.dependencies),
               "blocked_by": sorted(item.dependencies),
               "proof_validity": "NOT_ASSESSED"}
        if oid in assignments:
            cid, manifest = assignments[oid]
            record = execute(reviews[cid], manifest)
            row.update(candidate_id=cid, evidence=record,
                       replay=replay(reviews[cid], record),
                       disposition="EVIDENCE_REQUIRES_REVIEW")
        else:
            row["disposition"] = "NO_CHECK_ASSIGNED"
        results.append(row)
    return {"schema": "imia.obligation-orchestration.v1",
            "results": results, "unresolved_count": len(results),
            "proof_validity": "NOT_ASSESSED"}
