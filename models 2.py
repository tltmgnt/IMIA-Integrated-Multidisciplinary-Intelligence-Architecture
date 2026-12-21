from __future__ import annotations
from dataclasses import dataclass, field, asdict
from enum import Enum
from hashlib import sha256
import json
from typing import Any

@dataclass(frozen=True)
class SystemGraph:
    nodes: tuple[str, ...]
    edges: tuple[tuple[str, str], ...]

    def __post_init__(self):
        if len(set(self.nodes)) != len(self.nodes):
            raise ValueError("node identifiers must be unique")
        known = set(self.nodes)
        for edge in self.edges:
            if len(edge) != 2 or edge[0] not in known or edge[1] not in known:
                raise ValueError(f"edge references unknown or malformed node: {edge!r}")
            if edge[0] == edge[1]:
                raise ValueError("self-loops are not allowed in this graph contract")

class ClaimState(str, Enum):
    PROPOSED = "proposed"
    EVIDENCE_LINKED = "evidence_linked"
    COMPUTATION_VERIFIED = "computation_verified"
    DOMAIN_REVIEWED = "domain_reviewed"
    SCIENTIFICALLY_ACCEPTED = "scientifically_accepted"
    REJECTED = "rejected"

_ALLOWED = {
    ClaimState.PROPOSED: {ClaimState.EVIDENCE_LINKED, ClaimState.REJECTED},
    ClaimState.EVIDENCE_LINKED: {ClaimState.COMPUTATION_VERIFIED, ClaimState.REJECTED},
    ClaimState.COMPUTATION_VERIFIED: {ClaimState.DOMAIN_REVIEWED, ClaimState.REJECTED},
    ClaimState.DOMAIN_REVIEWED: {ClaimState.SCIENTIFICALLY_ACCEPTED, ClaimState.REJECTED},
    ClaimState.SCIENTIFICALLY_ACCEPTED: set(), ClaimState.REJECTED: set(),
}

@dataclass
class Claim:
    claim_id: str
    statement: str
    state: ClaimState = ClaimState.PROPOSED
    evidence_refs: list[str] = field(default_factory=list)
    review_record: str | None = None

    def transition(self, target: ClaimState, *, evidence_registry: set[str] | None = None,
                   independent_check: bool = False, domain_review: str | None = None):
        if target not in _ALLOWED[self.state]:
            raise ValueError(f"invalid claim transition: {self.state.value} -> {target.value}")
        if target == ClaimState.EVIDENCE_LINKED:
            if not self.evidence_refs or evidence_registry is None:
                raise ValueError("evidence-linked state requires references and a registry")
            if not set(self.evidence_refs) <= evidence_registry:
                raise ValueError("one or more evidence references are unregistered")
        if target == ClaimState.COMPUTATION_VERIFIED and not independent_check:
            raise ValueError("independent verification record is required")
        if target in (ClaimState.DOMAIN_REVIEWED, ClaimState.SCIENTIFICALLY_ACCEPTED):
            raise ValueError("domain review and scientific acceptance require a separately governed review workflow")
        self.state = target
        if domain_review:
            self.review_record = domain_review

@dataclass
class RunRecord:
    run_id: str
    inputs: dict[str, Any]
    outputs: dict[str, Any]
    checks: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def canonical_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"), default=str)

    def fingerprint(self) -> str:
        """Integrity fingerprint only; this does not authenticate the producer."""
        return sha256(self.canonical_json().encode()).hexdigest()
