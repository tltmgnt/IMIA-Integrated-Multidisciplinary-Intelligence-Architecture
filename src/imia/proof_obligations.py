"""Evidence-aware proof obligations. Status is not a proof certificate."""
from dataclasses import dataclass, field
from enum import Enum
import re


class State(str, Enum):
    OPEN = "OPEN"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    VERIFIED = "VERIFIED"


@dataclass
class Obligation:
    id: str
    problem_id: str
    statement: str
    source_sha256: str
    dependencies: tuple[str, ...] = ()
    state: State = State.OPEN
    evidence: list[str] = field(default_factory=list)


def validate_registry(items: list[Obligation]) -> None:
    """Validate references and acyclicity; verification requires external review."""
    by_id = {item.id: item for item in items}
    if len(by_id) != len(items):
        raise ValueError("duplicate obligation ID")
    for item in items:
        if not item.id or not item.problem_id or not item.statement.strip():
            raise ValueError("missing identity or statement")
        if not re.fullmatch(r"[0-9a-f]{64}", item.source_sha256):
            raise ValueError("invalid source digest")
        if item.state != State.OPEN and item.state != State.REVIEW_REQUIRED:
            raise ValueError("verified state requires independent review outside this registry")
        if any(dep not in by_id for dep in item.dependencies):
            raise ValueError("unknown dependency")
    visiting, visited = set(), set()

    def visit(key):
        if key in visiting:
            raise ValueError("dependency cycle")
        if key in visited:
            return
        visiting.add(key)
        for dep in by_id[key].dependencies:
            visit(dep)
        visiting.remove(key)
        visited.add(key)

    for key in by_id:
        visit(key)


def from_review_tasks(tasks: list[dict]) -> list[Obligation]:
    """Create review obligations, not inferred theorem statements."""
    result = []
    for task in tasks:
        problem = task["problem_id"]
        result.append(Obligation(
            id=problem + ":transcription", problem_id=problem,
            statement="Review exact statement, definitions and quantifiers against source pages.",
            source_sha256=task["source_sha256"], state=State.REVIEW_REQUIRED,
        ))
    validate_registry(result)
    return result
