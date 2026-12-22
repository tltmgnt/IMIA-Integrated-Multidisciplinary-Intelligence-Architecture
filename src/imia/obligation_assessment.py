"""Read-only assessment of execution consistency against proof obligations."""
from dataclasses import dataclass
from .proof_obligations import Obligation, validate_registry
from .execution_assessment import ExecutionAssessment


@dataclass(frozen=True)
class ObligationAssessment:
    obligation_id: str
    execution_consistent: bool
    unresolved: tuple[str, ...]
    errors: tuple[str, ...]
    proof_validity: str = "NOT_ASSESSED"


def assess_obligation(items: list[Obligation], obligation_id: str,
                      execution: ExecutionAssessment) -> ObligationAssessment:
    """Report unresolved registry dependencies; never change registry state.

    The caller must establish the relationship between the execution and the
    obligation separately. This assessment does not establish that relationship.
    """
    try:
        validate_registry(items)
    except ValueError as exc:
        return ObligationAssessment(obligation_id, execution.consistent, (),
                                    ("invalid registry: " + str(exc),))
    by_id = {item.id: item for item in items}
    if obligation_id not in by_id:
        return ObligationAssessment(obligation_id, execution.consistent, (),
                                    ("unknown obligation",))
    pending, seen = [obligation_id], set()
    while pending:
        key = pending.pop()
        if key in seen:
            continue
        seen.add(key)
        pending.extend(by_id[key].dependencies)
    errors = () if execution.consistent else ("execution inconsistent",)
    return ObligationAssessment(obligation_id, execution.consistent,
                                tuple(sorted(seen)), errors)
