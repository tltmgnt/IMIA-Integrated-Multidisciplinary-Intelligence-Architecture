"""Bind reviewed correspondence to a particular recorded prover execution.

This checks metadata and byte identities, not execution authenticity or proof validity.
"""
from dataclasses import dataclass
from hashlib import sha256
from .theorem_correspondence import assess_correspondence_graph


@dataclass(frozen=True)
class ExecutionBinding:
    obligation_id: str
    run_id: str
    environment_id: str
    toolchain: str
    dependency_sha256: str
    result_sha256: str


@dataclass(frozen=True)
class ExecutionBindingAssessment:
    obligation_id: str
    errors: tuple[str, ...]
    consistent: bool
    proof_validity: str = "NOT_ASSESSED"


def assess_execution_binding(binding, bundle, *, obligation_id):
    """Compare independently expected run metadata with the recorded execution."""
    if binding is None or bundle is None:
        return ExecutionBindingAssessment(obligation_id, ("missing binding or bundle",), False)
    errors = []
    if binding.obligation_id != obligation_id or bundle.obligation_id != obligation_id:
        errors.append("obligation mismatch")
    p = bundle.statement.provenance
    for name in ("run_id", "environment_id", "toolchain"):
        expected = getattr(binding, name)
        if not expected.strip() or expected != getattr(p, name):
            errors.append(name + " mismatch")
    if binding.dependency_sha256 != p.dependency_digest:
        errors.append("dependency digest mismatch")
    if binding.result_sha256 != bundle.statement.result_digest or binding.result_sha256 != sha256(bundle.result).hexdigest():
        errors.append("result digest mismatch")
    return ExecutionBindingAssessment(obligation_id, tuple(errors), not errors)


@dataclass(frozen=True)
class ExecutionCorrespondenceGraph:
    correspondence_graph: object
    executions: tuple[ExecutionBindingAssessment, ...]
    review_ready: bool
    proof_validity: str = "NOT_ASSESSED"


def assess_execution_correspondence_graph(items, root, reviews, statements, bundles,
        trusted_assumptions, correspondences, execution_bindings):
    """Require both correspondence and execution bindings at every reachable node."""
    graph = assess_correspondence_graph(items, root, reviews, statements, bundles,
                                        trusted_assumptions, correspondences)
    results = tuple(assess_execution_binding(execution_bindings.get(r.obligation_id),
                        bundles.get(r.obligation_id), obligation_id=r.obligation_id)
                    for r in graph.correspondence)
    return ExecutionCorrespondenceGraph(graph, results,
        graph.review_ready and bool(results) and all(r.consistent for r in results))
