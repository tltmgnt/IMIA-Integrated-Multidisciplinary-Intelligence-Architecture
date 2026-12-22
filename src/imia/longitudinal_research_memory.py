"""Append-only longitudinal research memory and reproducibility tracking.

Records preserve the exact mathematical statement and source versions to which
research events apply. The ledger verifies internal hash-chain consistency; it
does not authenticate authors, execute experiments, or establish mathematical truth.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

EVENT_TYPES = frozenset({
    "HYPOTHESIS_PROPOSED", "HYPOTHESIS_UPDATED", "EXPERIMENT_RECORDED",
    "CANDIDATE_SUPPORTED", "CANDIDATE_REFUTED", "CANDIDATE_INCONCLUSIVE",
    "COUNTEREXAMPLE_RECORDED", "FORMAL_EVIDENCE_RECORDED",
    "INDEPENDENT_REVIEW_RECORDED", "REPRODUCTION_RECORDED", "SUPERSESSION",
})
ZERO_DIGEST = "0" * 64


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value: object, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value: object, name: str, optional: bool = False) -> None:
    if optional and value == "":
        return
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(name + " must be a lowercase SHA-256 digest")


@dataclass(frozen=True)
class ResearchMemoryEvent:
    event_id: str
    sequence: int
    event_type: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    candidate_id: str
    research_track: str
    description: str
    parent_event_ids: tuple[str, ...]
    supersedes_event_id: str
    evidence_sha256: str
    reproducibility_manifest_sha256: str
    previous_event_sha256: str
    event_sha256: str

    def payload(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "event_sha256"}

    def validate_shape(self) -> None:
        for name in ("event_id", "problem_id", "statement_id", "candidate_id",
                     "research_track", "description"):
            _required(getattr(self, name), name)
        if self.event_type not in EVENT_TYPES:
            raise ValueError("unsupported event_type")
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int) or self.sequence < 1:
            raise ValueError("sequence must be a positive integer")
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be a positive integer")
        _sha(self.statement_sha256, "statement_sha256")
        _sha(self.source_sha256, "source_sha256")
        _sha(self.evidence_sha256, "evidence_sha256", optional=True)
        _sha(self.reproducibility_manifest_sha256, "reproducibility_manifest_sha256", optional=True)
        _sha(self.previous_event_sha256, "previous_event_sha256")
        _sha(self.event_sha256, "event_sha256")
        if len(set(self.parent_event_ids)) != len(self.parent_event_ids):
            raise ValueError("parent_event_ids must be unique")
        if self.supersedes_event_id and self.supersedes_event_id not in self.parent_event_ids:
            raise ValueError("superseded event must also be an explicit parent")
        if self.event_type == "REPRODUCTION_RECORDED" and not self.reproducibility_manifest_sha256:
            raise ValueError("reproduction event requires a reproducibility manifest digest")
        if self.event_sha256 != _digest(self.payload()):
            raise ValueError("event digest mismatch")


@dataclass(frozen=True)
class ResearchMemoryLedger:
    ledger_id: str
    events: tuple[ResearchMemoryEvent, ...]
    ledger_sha256: str


@dataclass(frozen=True)
class ResearchMemoryAssessment:
    ledger_id: str
    event_count: int
    valid_chain: bool
    stale_event_ids: tuple[str, ...]
    current_event_ids: tuple[str, ...]
    unresolved_parent_event_ids: tuple[str, ...]
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False
    assessment_sha256: str = ""


@dataclass(frozen=True)
class ResearchTimeline:
    ledger_id: str
    events: tuple[ResearchMemoryEvent, ...]
    event_count: int


def _ledger_digest(ledger_id: str, events: tuple[ResearchMemoryEvent, ...]) -> str:
    return _digest({"ledger_id": ledger_id, "events": [asdict(x) for x in events]})


def create_research_memory(ledger_id: str) -> ResearchMemoryLedger:
    _required(ledger_id, "ledger_id")
    events: tuple[ResearchMemoryEvent, ...] = ()
    return ResearchMemoryLedger(ledger_id, events, _ledger_digest(ledger_id, events))


def validate_research_memory(ledger: ResearchMemoryLedger) -> None:
    if not isinstance(ledger, ResearchMemoryLedger):
        raise ValueError("ResearchMemoryLedger required")
    _required(ledger.ledger_id, "ledger_id")
    known: dict[str, ResearchMemoryEvent] = {}
    previous = ZERO_DIGEST
    for index, event in enumerate(ledger.events, start=1):
        if not isinstance(event, ResearchMemoryEvent):
            raise ValueError("ledger contains an invalid event type")
        event.validate_shape()
        if event.sequence != index:
            raise ValueError("event sequence is not contiguous")
        if event.previous_event_sha256 != previous:
            raise ValueError("broken previous-event hash chain")
        if event.event_id in known:
            raise ValueError("duplicate event_id")
        for parent_id in event.parent_event_ids:
            parent = known.get(parent_id)
            if parent is None:
                raise ValueError("event references an unknown or forward parent")
            if (parent.problem_id != event.problem_id or
                parent.candidate_id != event.candidate_id):
                raise ValueError("parent event belongs to a different research subject")
        if event.supersedes_event_id:
            parent = known[event.supersedes_event_id]
            if (parent.statement_id != event.statement_id or
                parent.statement_version > event.statement_version):
                raise ValueError("invalid supersession statement binding")
        known[event.event_id] = event
        previous = event.event_sha256
    if ledger.ledger_sha256 != _ledger_digest(ledger.ledger_id, ledger.events):
        raise ValueError("ledger digest mismatch")


def append_research_event(
    ledger: ResearchMemoryLedger, *, event_id: str, event_type: str,
    problem_id: str, statement_id: str, statement_version: int,
    statement_sha256: str, source_sha256: str, candidate_id: str,
    research_track: str, description: str,
    parent_event_ids: Iterable[str] = (), supersedes_event_id: str = "",
    evidence_sha256: str = "", reproducibility_manifest_sha256: str = "",
) -> ResearchMemoryLedger:
    validate_research_memory(ledger)
    parents = tuple(parent_event_ids)
    provisional = ResearchMemoryEvent(
        event_id=event_id, sequence=len(ledger.events) + 1,
        event_type=event_type, problem_id=problem_id,
        statement_id=statement_id, statement_version=statement_version,
        statement_sha256=statement_sha256, source_sha256=source_sha256,
        candidate_id=candidate_id, research_track=research_track,
        description=description, parent_event_ids=parents,
        supersedes_event_id=supersedes_event_id,
        evidence_sha256=evidence_sha256,
        reproducibility_manifest_sha256=reproducibility_manifest_sha256,
        previous_event_sha256=(ledger.events[-1].event_sha256 if ledger.events else ZERO_DIGEST),
        event_sha256="",
    )
    event = ResearchMemoryEvent(**{
        **asdict(provisional), "event_sha256": _digest(provisional.payload())
    })
    event.validate_shape()
    updated = ResearchMemoryLedger(
        ledger.ledger_id, ledger.events + (event,),
        _ledger_digest(ledger.ledger_id, ledger.events + (event,)),
    )
    validate_research_memory(updated)
    return updated


def assess_research_memory(
    ledger: ResearchMemoryLedger,
    current_bindings: dict[str, tuple[int, str, str]],
) -> ResearchMemoryAssessment:
    """Compare records to current statement bindings: id -> (version, statement SHA, source SHA)."""
    validate_research_memory(ledger)
    if not isinstance(current_bindings, dict):
        raise ValueError("current_bindings must be a mapping")
    for statement_id, binding in current_bindings.items():
        _required(statement_id, "current statement_id")
        if not isinstance(binding, tuple) or len(binding) != 3:
            raise ValueError("each current binding must be (version, statement_sha256, source_sha256)")
        version, statement_sha, source_sha = binding
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise ValueError("current statement version must be positive")
        _sha(statement_sha, "current statement_sha256")
        _sha(source_sha, "current source_sha256")
    stale, current = [], []
    for event in ledger.events:
        binding = current_bindings.get(event.statement_id)
        if binding is None or binding != (event.statement_version, event.statement_sha256, event.source_sha256):
            stale.append(event.event_id)
        else:
            current.append(event.event_id)
    provisional = ResearchMemoryAssessment(
        ledger_id=ledger.ledger_id, event_count=len(ledger.events),
        valid_chain=True, stale_event_ids=tuple(stale),
        current_event_ids=tuple(current), unresolved_parent_event_ids=(),
    )
    return ResearchMemoryAssessment(**{
        **asdict(provisional), "assessment_sha256": _digest(asdict(provisional))
    })


def query_research_timeline(
    ledger: ResearchMemoryLedger, *, problem_id: str = "",
    candidate_id: str = "", research_track: str = "",
    event_types: Iterable[str] = (),
) -> ResearchTimeline:
    validate_research_memory(ledger)
    allowed = tuple(event_types)
    if any(kind not in EVENT_TYPES for kind in allowed):
        raise ValueError("unsupported event type filter")
    rows = tuple(event for event in ledger.events
                 if (not problem_id or event.problem_id == problem_id)
                 and (not candidate_id or event.candidate_id == candidate_id)
                 and (not research_track or event.research_track == research_track)
                 and (not allowed or event.event_type in allowed))
    return ResearchTimeline(ledger.ledger_id, rows, len(rows))


def validate_research_memory_assessment(assessment: ResearchMemoryAssessment) -> None:
    if not isinstance(assessment, ResearchMemoryAssessment):
        raise ValueError("ResearchMemoryAssessment required")
    if (assessment.proof_validity != "NOT_VERIFIED" or
        assessment.theorem_resolution != "NOT_ASSESSED" or
        assessment.claim_state_mutated):
        raise ValueError("research memory cannot promote proof validity or mutate theorem claims")
    payload = {**asdict(assessment), "assessment_sha256": ""}
    if _digest(payload) != assessment.assessment_sha256:
        raise ValueError("assessment digest mismatch")
