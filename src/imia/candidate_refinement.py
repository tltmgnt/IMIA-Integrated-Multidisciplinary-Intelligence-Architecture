"""Immutable, provenance-preserving refinement of mathematical candidates.

Refinement records organize explicit human/agent supplied revisions and feedback.
They do not synthesize mathematics, execute a prover, or establish truth.
"""
from dataclasses import dataclass
import hashlib
import json
import re


FEEDBACK_KINDS = frozenset({
    "COUNTEREXAMPLE",
    "STRUCTURAL_GAP",
    "INCONCLUSIVE",
    "REJECTED",
    "INDEPENDENT_SUPPORT",
})


@dataclass(frozen=True)
class RefinementFeedback:
    kind: str
    reference: str

    def validate(self) -> None:
        if self.kind not in FEEDBACK_KINDS:
            raise ValueError("unsupported feedback kind")
        if not isinstance(self.reference, str) or not self.reference.strip():
            raise ValueError("feedback requires a non-empty evidence reference")


@dataclass(frozen=True)
class CandidateRevision:
    revision_id: str
    problem_id: str
    parent_revision_id: str | None
    statement: str
    source_sha256: str
    revision_number: int
    feedback: tuple[RefinementFeedback, ...] = ()
    status: str = "CANDIDATE_ONLY"
    proof_validity: str = "NOT_VERIFIED"


@dataclass(frozen=True)
class RefinementRegistry:
    revisions: tuple[CandidateRevision, ...] = ()


def _digest(value: dict) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def validate_registry(registry: RefinementRegistry) -> None:
    by_id = {}
    for revision in registry.revisions:
        if revision.revision_id in by_id:
            raise ValueError("duplicate revision ID")
        by_id[revision.revision_id] = revision
        if not revision.problem_id.strip() or not revision.statement.strip():
            raise ValueError("revision identity and statement are required")
        if not re.fullmatch(r"[0-9a-f]{64}", revision.source_sha256):
            raise ValueError("invalid source digest")
        if revision.revision_number < 0:
            raise ValueError("revision number must be nonnegative")
        if revision.status != "CANDIDATE_ONLY" or revision.proof_validity != "NOT_VERIFIED":
            raise ValueError("refinement cannot promote proof status")
        for item in revision.feedback:
            item.validate()
    for revision in registry.revisions:
        parent_id = revision.parent_revision_id
        if parent_id is None:
            if revision.revision_number != 0:
                raise ValueError("initial revision number must be zero")
            continue
        parent = by_id.get(parent_id)
        if parent is None:
            raise ValueError("unknown parent revision")
        if parent.problem_id != revision.problem_id:
            raise ValueError("parent belongs to a different problem")
        if parent.source_sha256 != revision.source_sha256:
            raise ValueError("source digest changed across revisions")
        if revision.revision_number != parent.revision_number + 1:
            raise ValueError("revision number must follow its parent")
    # Parent references must form a rooted, acyclic lineage.
    for revision in registry.revisions:
        seen = set()
        current = revision
        while current.parent_revision_id is not None:
            if current.revision_id in seen:
                raise ValueError("revision lineage cycle")
            seen.add(current.revision_id)
            current = by_id[current.parent_revision_id]


def register_candidate(
    problem_id: str, statement: str, source_sha256: str
) -> tuple[RefinementRegistry, CandidateRevision]:
    """Register an explicitly supplied initial statement as an unverified candidate."""
    if not isinstance(problem_id, str) or not problem_id.strip():
        raise ValueError("problem_id is required")
    if not isinstance(statement, str) or not statement.strip():
        raise ValueError("candidate statement is required")
    if not isinstance(source_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", source_sha256):
        raise ValueError("invalid source digest")
    statement = statement.strip()
    revision_id = "revision-" + _digest({
        "problem_id": problem_id, "statement": statement,
        "source_sha256": source_sha256, "parent": None,
    })
    revision = CandidateRevision(
        revision_id, problem_id, None, statement, source_sha256, 0
    )
    registry = RefinementRegistry((revision,))
    validate_registry(registry)
    return registry, revision


def refine_candidate(
    registry: RefinementRegistry,
    parent_revision_id: str,
    revised_statement: str,
    feedback: tuple[RefinementFeedback, ...],
) -> tuple[RefinementRegistry, CandidateRevision]:
    """Append an explicit revision; prior records remain unchanged."""
    validate_registry(registry)
    by_id = {item.revision_id: item for item in registry.revisions}
    parent = by_id.get(parent_revision_id)
    if parent is None:
        raise ValueError("unknown parent revision")
    if not isinstance(revised_statement, str) or not revised_statement.strip():
        raise ValueError("revised statement is required")
    if not isinstance(feedback, tuple) or not feedback:
        raise ValueError("at least one explicit feedback item is required")
    for item in feedback:
        item.validate()
    statement = revised_statement.strip()
    feedback_payload = tuple(sorted((item.kind, item.reference.strip()) for item in feedback))
    revision_id = "revision-" + _digest({
        "problem_id": parent.problem_id,
        "parent": parent.revision_id,
        "statement": statement,
        "source_sha256": parent.source_sha256,
        "feedback": feedback_payload,
    })
    if revision_id in by_id:
        raise ValueError("identical revision already exists")
    revision = CandidateRevision(
        revision_id=revision_id,
        problem_id=parent.problem_id,
        parent_revision_id=parent.revision_id,
        statement=statement,
        source_sha256=parent.source_sha256,
        revision_number=parent.revision_number + 1,
        feedback=tuple(sorted(feedback, key=lambda item: (item.kind, item.reference))),
    )
    updated = RefinementRegistry(registry.revisions + (revision,))
    validate_registry(updated)
    return updated, revision
