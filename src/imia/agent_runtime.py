"""Bounded, provider-independent scientific proposal runtime.

Outputs are proposals only. This module never establishes scientific truth.
"""
from dataclasses import dataclass, asdict
from typing import Protocol
import json


class Provider(Protocol):
    def generate(self, role: str, context: dict) -> str:
        """Return a JSON object as text."""
        ...


@dataclass(frozen=True)
class Proposal:
    role: str
    statement: str
    evidence_ids: tuple[str, ...]
    status: str = "PROPOSED"


@dataclass(frozen=True)
class RunResult:
    proposals: tuple[Proposal, ...]
    completed: bool
    error: str | None = None

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)


class MockProvider:
    """Deterministic fixture; not a scientific reasoning model."""
    def generate(self, role: str, context: dict) -> str:
        return json.dumps({
            "statement": f"Review {role} for: {context['question']}",
            "evidence_ids": [],
        })


ROLES = ("research", "representation", "gap_analysis", "hypothesis", "red_team")


def parse_proposal(role: str, raw: str, allowed_ids: set[str]) -> Proposal:
    """Reject malformed responses and references not supplied by the caller."""
    if not isinstance(raw, str) or len(raw) > 100_000:
        raise ValueError("response must be bounded text")
    data = json.loads(raw)
    if not isinstance(data, dict) or set(data) != {"statement", "evidence_ids"}:
        raise ValueError("expected statement and evidence_ids only")
    statement = data["statement"]
    ids = data["evidence_ids"]
    if not isinstance(statement, str) or not statement.strip() or len(statement) > 10000:
        raise ValueError("invalid statement")
    if not isinstance(ids, list) or any(not isinstance(i, str) for i in ids):
        raise ValueError("invalid evidence_ids")
    if len(ids) != len(set(ids)) or not set(ids) <= allowed_ids:
        raise ValueError("duplicate or unknown evidence reference")
    return Proposal(role, statement.strip(), tuple(ids))


def run_research(provider: Provider, question: str, evidence_ids: tuple[str, ...] = ()) -> RunResult:
    """Run a fixed, bounded sequence; stop on invalid output or provider failure.

    References are checked for membership only, not authenticity or support.
    """
    if not isinstance(question, str) or not question.strip() or len(question) > 10000:
        raise ValueError("question must be nonempty bounded text")
    if any(not isinstance(i, str) or not i.strip() for i in evidence_ids):
        raise ValueError("invalid evidence ID")
    allowed = set(evidence_ids)
    proposals: list[Proposal] = []
    for role in ROLES:
        context = {
            "question": question,
            "evidence_ids": sorted(allowed),
            "prior_proposals": [asdict(p) for p in proposals],
            "output_contract": {"statement": "string", "evidence_ids": ["known ID"]},
        }
        try:
            proposals.append(parse_proposal(role, provider.generate(role, context), allowed))
        except Exception as exc:
            return RunResult(tuple(proposals), False, f"{role}: {type(exc).__name__}")
    return RunResult(tuple(proposals), True)
