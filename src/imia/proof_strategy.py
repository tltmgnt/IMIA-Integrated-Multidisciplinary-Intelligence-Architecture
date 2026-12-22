"""Draft proof strategy graphs; structural validity is not proof validity."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Node:
    id: str
    statement: str
    dependencies: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()


@dataclass(frozen=True)
class Strategy:
    problem_id: str
    source_sha256: str
    root: str
    nodes: tuple[Node, ...]
    status: str = "DRAFT"

    def validate(self) -> None:
        if self.status != "DRAFT" or not self.problem_id:
            raise ValueError("only identified draft strategies supported")
        if not re.fullmatch(r"[0-9a-f]{64}", self.source_sha256):
            raise ValueError("invalid source digest")
        by_id = {n.id: n for n in self.nodes}
        if len(by_id) != len(self.nodes) or self.root not in by_id:
            raise ValueError("duplicate node or missing root")
        for n in self.nodes:
            if not n.id or not n.statement.strip():
                raise ValueError("missing node identity or statement")
            if len(set(n.dependencies)) != len(n.dependencies):
                raise ValueError("duplicate dependency")
            if any(d not in by_id for d in n.dependencies):
                raise ValueError("unknown dependency")
        visiting, visited = set(), set()

        def visit(key):
            if key in visiting:
                raise ValueError("circular dependency")
            if key in visited:
                return
            visiting.add(key)
            for dep in by_id[key].dependencies:
                visit(dep)
            visiting.remove(key)
            visited.add(key)

        visit(self.root)
        if len(visited) != len(by_id):
            raise ValueError("unreachable node")


def draft_strategy(problem_id: str, source_sha256: str, obligation_id: str) -> Strategy:
    strategy = Strategy(problem_id, source_sha256, obligation_id,
                        (Node(obligation_id, "Review exact statement, definitions and quantifiers against source pages."),))
    strategy.validate()
    return strategy
