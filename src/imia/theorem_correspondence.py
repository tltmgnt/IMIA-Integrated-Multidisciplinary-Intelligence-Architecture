"""Check independently reviewed theorem-to-statement bindings.

Caller-supplied correspondence records are not authenticated or proven here.
The caller must establish their authority and the actual execution provenance.
"""
from dataclasses import dataclass
from hashlib import sha256
from .artifact_binding import assess_artifact_graph
from .statement_correspondence import StatementStructure


@dataclass(frozen=True)
class TheoremCorrespondence:
    obligation_id: str
    source_sha256: str
    formal: StatementStructure
    theorem_sha256: str
    candidate_sha256: str
    reviewer: str
    rationale: str
    decision: str


@dataclass(frozen=True)
class CorrespondenceAssessment:
    obligation_id: str
    errors: tuple[str, ...]
    consistent: bool
    proof_validity: str = "NOT_ASSESSED"


def assess_correspondence(record, bundle, *, obligation_id, source_sha256, formal):
    """Compare an independently supplied review with the current artifacts."""
    errors = []
    if record is None or bundle is None:
        return CorrespondenceAssessment(obligation_id, ("missing record or bundle",), False)
    if record.obligation_id != obligation_id or bundle.obligation_id != obligation_id:
        errors.append("obligation mismatch")
    if record.source_sha256 != source_sha256 or sha256(bundle.source).hexdigest() != source_sha256:
        errors.append("source mismatch")
    if record.formal != formal or bundle.formal != formal:
        errors.append("formal statement mismatch")
    if record.theorem_sha256 != sha256(bundle.theorem).hexdigest():
        errors.append("theorem mismatch")
    if record.candidate_sha256 != sha256(bundle.candidate).hexdigest():
        errors.append("candidate mismatch")
    if record.decision != "ACCEPTED" or not record.reviewer.strip() or not record.rationale.strip():
        errors.append("correspondence not accepted")
    return CorrespondenceAssessment(obligation_id, tuple(errors), not errors)


@dataclass(frozen=True)
class CorrespondenceGraphAssessment:
    artifact_graph: object
    correspondence: tuple[CorrespondenceAssessment, ...]
    review_ready: bool
    proof_validity: str = "NOT_ASSESSED"


def assess_correspondence_graph(items, root, reviews, statements, bundles,
                                trusted_assumptions, correspondences):
    """Require current correspondence for every reachable proof obligation."""
    graph = assess_artifact_graph(items, root, reviews, statements, bundles,
                                  trusted_assumptions)
    by_id = {item.id: item for item in items}
    results = []
    for key, _ in graph.artifact_statuses:
        pair = statements.get(key)
        if pair is None:
            results.append(CorrespondenceAssessment(key, ("missing statements",), False))
            continue
        results.append(assess_correspondence(correspondences.get(key), bundles.get(key),
            obligation_id=key, source_sha256=by_id[key].source_sha256, formal=pair[1]))
    return CorrespondenceGraphAssessment(graph, tuple(results),
                                         graph.review_ready and bool(results)
                                         and all(r.consistent for r in results))
