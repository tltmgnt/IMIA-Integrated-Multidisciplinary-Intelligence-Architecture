"""Read-only integration of semantic review and execution consistency."""
from dataclasses import dataclass
from .proof_obligations import Obligation
from .statement_correspondence import StatementStructure
from .semantic_registry import ReviewRegistry
from .execution_assessment import ExecutionAssessment
from .obligation_assessment import assess_obligation


@dataclass(frozen=True)
class BoundExecution:
    """Caller-declared association, not authenticated evidence."""
    obligation_id: str
    source_sha256: str
    formal: StatementStructure
    assessment: ExecutionAssessment


@dataclass(frozen=True)
class IntegratedAssessment:
    obligation_id: str
    semantic_status: str
    execution_consistent: bool
    review_gate_passed: bool
    unresolved_obligations: tuple[str, ...]
    errors: tuple[str, ...]
    proof_validity: str = "NOT_ASSESSED"


def assess_integrated(items: list[Obligation], obligation_id: str,
                      original: StatementStructure, formal: StatementStructure,
                      reviews: ReviewRegistry, execution: BoundExecution
                      ) -> IntegratedAssessment:
    """Gate review readiness only; never promote any obligation to VERIFIED.

    Caller must establish execution provenance and that the supplied formal
    representation is the one checked by the execution.
    """
    base = assess_obligation(items, obligation_id, execution.assessment)
    errors = list(base.errors)
    by_id = {item.id: item for item in items}
    target = by_id.get(obligation_id)
    if target is None:
        errors.append("missing obligation")
    else:
        if original.statement != target.statement:
            errors.append("original statement mismatch")
        if execution.source_sha256 != target.source_sha256:
            errors.append("source digest mismatch")
    if execution.obligation_id != obligation_id:
        errors.append("execution obligation mismatch")
    if execution.formal != formal:
        errors.append("execution formal statement mismatch")
    semantic = reviews.assess(obligation_id, original, formal)
    if not semantic["semantic_gate_passed"]:
        errors.append("semantic review " + semantic["status"])
    return IntegratedAssessment(obligation_id, semantic["status"],
                                base.execution_consistent, not errors,
                                base.unresolved, tuple(errors))
