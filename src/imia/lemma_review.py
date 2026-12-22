"""Review records for draft mathematical candidates, not proof certificates."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Review:
    candidate_id: str
    problem_id: str
    statement: str
    strategy_node: str
    status: str = "PROPOSED"
    evidence: tuple[str, ...] = ()
    counterexamples: tuple[str, ...] = ()

    def validate(self, nodes: set[str]) -> None:
        if not all(x.strip() for x in (self.candidate_id, self.problem_id, self.statement)):
            raise ValueError("missing candidate identity or statement")
        if self.strategy_node not in nodes:
            raise ValueError("unknown strategy node")
        if self.status not in {"PROPOSED", "UNDER_REVIEW", "REJECTED", "INCONCLUSIVE"}:
            raise ValueError("unsupported review status")
        if any(not x.strip() for x in self.evidence + self.counterexamples):
            raise ValueError("empty evidence reference")
        if self.status == "REJECTED" and not self.counterexamples:
            raise ValueError("rejection requires a counterexample reference")


def validate_reviews(reviews: list[Review], nodes_by_problem: dict[str, set[str]]) -> None:
    seen = set()
    for review in reviews:
        key = (review.problem_id, review.candidate_id)
        if key in seen:
            raise ValueError("duplicate candidate")
        seen.add(key)
        if review.problem_id not in nodes_by_problem:
            raise ValueError("unknown problem")
        review.validate(nodes_by_problem[review.problem_id])
