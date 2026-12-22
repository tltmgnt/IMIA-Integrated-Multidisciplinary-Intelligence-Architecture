"""Whole-graph review readiness using caller-supplied execution bindings."""
from dataclasses import dataclass
from .dependency_readiness import assess_dependency_readiness
from .integrated_assessment import BoundExecution, assess_integrated
from .proof_obligations import Obligation
from .semantic_registry import ReviewRegistry
from .statement_correspondence import StatementStructure


@dataclass(frozen=True)
class WholeProofAssessment:
    root: str
    semantic_ready: bool
    execution_statuses: tuple[tuple[str, str], ...]
    blockers: tuple[str, ...]
    errors: tuple[str, ...]
    review_ready: bool
    proof_validity: str = "NOT_ASSESSED"


def assess_whole_proof(
    items: list[Obligation], root: str, reviews: ReviewRegistry,
    statements: dict[str, tuple[StatementStructure, StatementStructure]],
    executions: dict[str, BoundExecution],
) -> WholeProofAssessment:
    """Require semantic and execution consistency at every reachable node.

    Caller must independently establish execution provenance and binding to
    actual checked artifacts. This is not proof verification.
    """
    semantic = assess_dependency_readiness(items, root, reviews, statements)
    if semantic.errors:
        return WholeProofAssessment(root, False, (), (), semantic.errors, False)
    statuses, blockers, errors = [], set(semantic.blockers), []
    for key, _ in semantic.statuses:
        pair = statements.get(key)
        execution = executions.get(key)
        if pair is None:
            status = "MISSING_STATEMENTS"
        elif execution is None:
            status = "MISSING_EXECUTION"
        else:
            result = assess_integrated(items, key, *pair, reviews, execution)
            # Separate execution/identity failures from semantic review failures.
            execution_errors = tuple(e for e in result.errors
                                     if not e.startswith("semantic review "))
            if execution_errors or not result.execution_consistent:
                status = "INCONSISTENT_EXECUTION"
                errors.extend(key + ": " + e for e in execution_errors)
            else:
                status = "CONSISTENT"
        statuses.append((key, status))
        if status != "CONSISTENT":
            blockers.add(key)
    return WholeProofAssessment(root, semantic.semantic_ready, tuple(statuses),
                                tuple(sorted(blockers)), tuple(errors),
                                semantic.semantic_ready and not blockers and not errors)
