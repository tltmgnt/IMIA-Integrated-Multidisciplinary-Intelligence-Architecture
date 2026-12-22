"""Read-only semantic readiness across the obligation dependency closure."""
from dataclasses import dataclass
from .proof_obligations import Obligation, validate_registry
from .statement_correspondence import StatementStructure
from .semantic_registry import ReviewRegistry


@dataclass(frozen=True)
class DependencyReadiness:
    root: str
    statuses: tuple[tuple[str, str], ...]
    blockers: tuple[str, ...]
    errors: tuple[str, ...]
    semantic_ready: bool
    proof_validity: str = "NOT_ASSESSED"


def assess_dependency_readiness(
    items: list[Obligation], root: str, reviews: ReviewRegistry,
    statements: dict[str, tuple[StatementStructure, StatementStructure]],
) -> DependencyReadiness:
    """Assess current reviews for every reachable obligation; never promote state."""
    try:
        validate_registry(items)
    except ValueError as exc:
        return DependencyReadiness(root, (), (), ("invalid registry: " + str(exc),), False)
    by_id = {item.id: item for item in items}
    if root not in by_id:
        return DependencyReadiness(root, (), (), ("unknown root",), False)
    pending, seen = [root], set()
    while pending:
        key = pending.pop()
        if key not in seen:
            seen.add(key)
            pending.extend(by_id[key].dependencies)
    statuses, blockers, errors = [], [], []
    for key in sorted(seen):
        pair = statements.get(key)
        if pair is None:
            status = "MISSING_STATEMENTS"
        elif pair[0].statement != by_id[key].statement:
            status = "ORIGINAL_MISMATCH"
        else:
            status = reviews.assess(key, *pair)["status"]
        statuses.append((key, status))
        if status != "ACCEPTED":
            blockers.append(key)
    return DependencyReadiness(root, tuple(statuses), tuple(blockers),
                               tuple(errors), not blockers)
