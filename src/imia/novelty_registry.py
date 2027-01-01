"""Fail-closed lifecycle registry for IMIA novelty hypotheses.

This registry records evaluation evidence; it does not determine scientific truth,
authenticate external identities, or independently validate caller-supplied artifacts.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Iterable, Mapping


STATES = (
    "DRAFT",
    "REGISTERED",
    "PREREGISTERED",
    "IMPLEMENTED",
    "TESTED",
    "EVALUATED",
    "INDEPENDENTLY_REPRODUCED",
    "HUMAN_REVIEWED",
)
DECISIONS = ("SUPPORTED", "NARROWED", "REJECTED", "INCONCLUSIVE")
NEXT_STATE = {
    "DRAFT": "REGISTERED",
    "REGISTERED": "PREREGISTERED",
    "PREREGISTERED": "IMPLEMENTED",
    "IMPLEMENTED": "TESTED",
    "TESTED": "EVALUATED",
    "EVALUATED": "INDEPENDENTLY_REPRODUCED",
    "INDEPENDENTLY_REPRODUCED": "HUMAN_REVIEWED",
}
REQUIRED_EVIDENCE = {
    "REGISTERED": {"prior_art", "falsifier"},
    "PREREGISTERED": {"protocol", "baseline", "acceptance_threshold"},
    "IMPLEMENTED": {"implementation"},
    "TESTED": {"test_result"},
    "EVALUATED": {"comparative_result"},
    "INDEPENDENTLY_REPRODUCED": {"reproduction"},
    "HUMAN_REVIEWED": {"human_review"},
}
FINAL_EVIDENCE = {"SUPPORTED", "NARROWED", "REJECTED", "INCONCLUSIVE"}


@dataclass(frozen=True)
class Evidence:
    """Caller-referenced evidence envelope; authenticity is not implied."""

    evidence_id: str
    kind: str
    actor: str
    artifact_ref: str
    commit_sha: str = ""
    independent: bool = False
    conflict_declared: bool = False
    depends_on: tuple[str, ...] = ()
    supersedes_id: str = ""


@dataclass(frozen=True)
class Transition:
    claim_id: str
    from_state: str
    to_state: str
    actor: str
    rationale: str
    evidence_ids: tuple[str, ...]
    commit_sha: str
    metadata: Mapping[str, str] = field(default_factory=dict)


@dataclass
class _Claim:
    claim_id: str
    owner: str
    statement: str
    prior_art_boundary: str
    falsifiers: tuple[str, ...]
    components: tuple[str, ...]
    state: str = "DRAFT"
    commit_sha: str = ""
    narrowed_statement: str = ""
    evidence: dict[str, Evidence] = field(default_factory=dict)
    invalidated_evidence: dict[str, str] = field(default_factory=dict)


class NoveltyRegistry:
    """Single-process registry with strict sequential, evidence-gated transitions.

    Persistence, signatures, concurrent writes, and external evidence resolution are
    deliberately out of scope for this first increment.
    """

    def __init__(self) -> None:
        self._claims: dict[str, _Claim] = {}
        self._history: list[Transition] = []

    def register_claim(
        self,
        claim_id: str,
        owner: str,
        statement: str,
        prior_art_boundary: str,
        falsifiers: Iterable[str],
        components: Iterable[str],
    ) -> None:
        values = (claim_id, owner, statement, prior_art_boundary)
        if any(not isinstance(value, str) or not value.strip() for value in values):
            raise ValueError("claim ID, owner, statement, and prior-art boundary are required")
        falsifier_items = tuple(falsifiers)
        component_items = tuple(components)
        if not falsifier_items or any(not isinstance(x, str) or not x.strip() for x in falsifier_items):
            raise ValueError("at least one non-empty falsifier is required")
        if not component_items or any(not isinstance(x, str) or not x.strip() for x in component_items):
            raise ValueError("at least one non-empty component reference is required")
        if claim_id in self._claims:
            raise ValueError(f"duplicate claim: {claim_id}")
        self._claims[claim_id] = _Claim(
            claim_id, owner, statement, prior_art_boundary,
            falsifier_items, component_items,
        )

    def add_evidence(self, claim_id: str, evidence: Evidence) -> None:
        claim = self._get_claim(claim_id)
        if not isinstance(evidence, Evidence):
            raise ValueError("evidence must be an Evidence record")
        fields = (
            evidence.evidence_id, evidence.kind, evidence.actor, evidence.artifact_ref,
        )
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("evidence ID, kind, actor, and artifact reference are required")
        if evidence.evidence_id in claim.evidence:
            raise ValueError(f"duplicate evidence ID: {evidence.evidence_id}")
        if not isinstance(evidence.depends_on, tuple) or any(
            not isinstance(dependency, str) or not dependency.strip()
            for dependency in evidence.depends_on
        ):
            raise ValueError("evidence dependencies must be a tuple of non-empty evidence IDs")
        if len(evidence.depends_on) != len(set(evidence.depends_on)):
            raise ValueError("evidence dependencies must contain unique evidence IDs")
        if evidence.evidence_id in evidence.depends_on or any(
            dependency not in claim.evidence for dependency in evidence.depends_on
        ):
            raise ValueError("evidence dependencies must reference previously registered evidence")
        if any(dependency in claim.invalidated_evidence for dependency in evidence.depends_on):
            raise ValueError("evidence dependencies cannot reference invalidated evidence")
        if not isinstance(evidence.supersedes_id, str):
            raise ValueError("superseded evidence ID must be a string")
        if evidence.supersedes_id and evidence.supersedes_id not in claim.evidence:
            raise ValueError("superseded evidence must already exist on this claim")
        if evidence.supersedes_id in claim.invalidated_evidence:
            raise ValueError("evidence cannot supersede invalidated evidence")
        if claim.commit_sha and evidence.commit_sha != claim.commit_sha:
            raise ValueError("stale or mismatched evidence commit")
        claim.evidence[evidence.evidence_id] = evidence

    def transition(
        self,
        claim_id: str,
        target: str,
        actor: str,
        rationale: str,
        evidence_ids: Iterable[str],
        *,
        commit_sha: str = "",
        metadata: Mapping[str, str] | None = None,
    ) -> Transition:
        claim = self._get_claim(claim_id)
        if not isinstance(actor, str) or not actor.strip() or not isinstance(rationale, str) or not rationale.strip():
            raise ValueError("actor and rationale are required")
        if claim.invalidated_evidence:
            raise ValueError("claim evidence is stale; create a new claim revision and revalidate")
        if target != NEXT_STATE.get(claim.state) and not (
            claim.state == "HUMAN_REVIEWED" and target in DECISIONS
        ):
            raise ValueError(f"invalid transition: {claim.state} -> {target}")
        ids = tuple(evidence_ids)
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate evidence IDs in transition")
        if any(evidence_id not in claim.evidence for evidence_id in ids):
            raise ValueError("transition references unregistered evidence")
        selected = [claim.evidence[evidence_id] for evidence_id in ids]
        if any(item.evidence_id in claim.invalidated_evidence for item in selected):
            raise ValueError("transition cannot use invalidated evidence")
        kinds = {item.kind for item in selected}

        required = REQUIRED_EVIDENCE.get(target, set())
        missing = required - kinds
        if missing:
            raise ValueError(f"missing required evidence kinds: {', '.join(sorted(missing))}")

        next_commit = claim.commit_sha
        if target == "IMPLEMENTED":
            if not commit_sha or len(commit_sha) != 40 or any(c not in "0123456789abcdef" for c in commit_sha.lower()):
                raise ValueError("IMPLEMENTED requires a full 40-character commit SHA")
            next_commit = commit_sha.lower()
            if any(item.commit_sha != next_commit for item in selected):
                raise ValueError("implementation evidence must bind to the implementation commit")
        elif claim.commit_sha:
            if commit_sha and commit_sha.lower() != claim.commit_sha:
                raise ValueError("transition commit does not match current implementation")
            if any(item.commit_sha != claim.commit_sha for item in selected):
                raise ValueError("stale or mismatched evidence commit")

        if target == "INDEPENDENTLY_REPRODUCED":
            if not any(item.independent and item.actor != claim.owner and item.actor == actor
                       for item in selected if item.kind == "reproduction"):
                raise ValueError("reproduction must be independently performed by the recorded non-owner actor")
        if target == "HUMAN_REVIEWED":
            if not any(item.actor != claim.owner and item.actor == actor and item.conflict_declared
                       for item in selected if item.kind == "human_review"):
                raise ValueError("human review requires the recorded non-owner reviewer and conflict declaration")
        if target in FINAL_EVIDENCE:
            if not any(item.kind == "panel_decision" and item.actor != claim.owner
                       and item.actor == actor and item.conflict_declared for item in selected):
                raise ValueError("final decision requires a matching non-owner panel decision record")
            if target == "NARROWED":
                narrowed = (metadata or {}).get("narrowed_statement", "")
                if not isinstance(narrowed, str) or not narrowed.strip():
                    raise ValueError("NARROWED requires a non-empty narrowed_statement")
            if claim.state != "HUMAN_REVIEWED":
                raise ValueError("final novelty decision requires completed human review")

        transition = Transition(
            claim_id=claim_id,
            from_state=claim.state,
            to_state=target,
            actor=actor,
            rationale=rationale,
            evidence_ids=ids,
            commit_sha=next_commit,
            metadata=dict(metadata or {}),
        )
        # Mutate only after every precondition has passed.
        claim.state = target
        claim.commit_sha = next_commit
        if target == "NARROWED":
            claim.narrowed_statement = str((metadata or {})["narrowed_statement"])
        self._history.append(transition)
        return transition

    def invalidate_evidence(
        self, claim_id: str, evidence_id: str, actor: str, rationale: str
    ) -> tuple[str, ...]:
        """Invalidate an evidence item and all transitive dependents, preserving records."""
        claim = self._get_claim(claim_id)
        if evidence_id not in claim.evidence:
            raise ValueError("cannot invalidate unregistered evidence")
        if not isinstance(actor, str) or not actor.strip() or not isinstance(rationale, str) or not rationale.strip():
            raise ValueError("invalidation actor and rationale are required")
        affected = {evidence_id}
        changed = True
        while changed:
            changed = False
            for item in claim.evidence.values():
                if item.evidence_id not in affected and any(dep in affected for dep in item.depends_on):
                    affected.add(item.evidence_id)
                    changed = True
        newly_invalidated = tuple(sorted(
            item for item in affected if item not in claim.invalidated_evidence
        ))
        if not newly_invalidated:
            raise ValueError("evidence and its dependents are already invalidated")
        for item in newly_invalidated:
            claim.invalidated_evidence[item] = rationale
        self._history.append(Transition(
            claim_id=claim_id,
            from_state=claim.state,
            to_state=claim.state,
            actor=actor,
            rationale=rationale,
            evidence_ids=newly_invalidated,
            commit_sha=claim.commit_sha,
            metadata={"event": "EVIDENCE_INVALIDATED", "root_evidence_id": evidence_id},
        ))
        return newly_invalidated

    def invalidate_commit(
        self, claim_id: str, current_commit_sha: str, actor: str, rationale: str
    ) -> tuple[str, ...]:
        """Invalidate commit-bound evidence when the implementation revision changes."""
        claim = self._get_claim(claim_id)
        if (
            not isinstance(current_commit_sha, str)
            or len(current_commit_sha) != 40
            or any(char not in "0123456789abcdef" for char in current_commit_sha.lower())
        ):
            raise ValueError("current commit must be a full 40-character hexadecimal SHA")
        if not isinstance(actor, str) or not actor.strip() or not isinstance(rationale, str) or not rationale.strip():
            raise ValueError("invalidation actor and rationale are required")
        if current_commit_sha.lower() == claim.commit_sha:
            raise ValueError("implementation commit has not changed")
        roots = [
            item.evidence_id for item in claim.evidence.values()
            if item.commit_sha and item.commit_sha != current_commit_sha.lower()
            and item.evidence_id not in claim.invalidated_evidence
        ]
        affected: set[str] = set()
        for root in roots:
            if root not in claim.invalidated_evidence:
                affected.update(self.invalidate_evidence(claim_id, root, actor, rationale))
        if not affected:
            raise ValueError("no prior commit-bound evidence requires invalidation")
        return tuple(sorted(affected))

    def claim(self, claim_id: str) -> dict:
        claim = self._get_claim(claim_id)
        return {
            "claim_id": claim.claim_id,
            "owner": claim.owner,
            "statement": claim.statement,
            "prior_art_boundary": claim.prior_art_boundary,
            "falsifiers": claim.falsifiers,
            "components": claim.components,
            "state": "REVALIDATION_REQUIRED" if claim.invalidated_evidence else claim.state,
            "recorded_state": claim.state,
            "invalidated_evidence": dict(claim.invalidated_evidence),
            "commit_sha": claim.commit_sha,
            "narrowed_statement": claim.narrowed_statement,
            "evidence": {key: asdict(value) for key, value in claim.evidence.items()},
        }

    def history(self) -> tuple[Transition, ...]:
        return tuple(self._history)

    def _get_claim(self, claim_id: str) -> _Claim:
        try:
            return self._claims[claim_id]
        except KeyError as exc:
            raise KeyError(f"unknown novelty claim: {claim_id}") from exc
