"""TECT-X lifecycle and replayable scientific memory (single writer).

Records explicit decisions, not automatic judgments of scientific truth.
"""
from dataclasses import dataclass, asdict
import json
from pathlib import Path

TRANSITIONS = {
    "proposed": {"under_review"},
    "under_review": {"supported", "rejected", "inconclusive"},
    "inconclusive": {"under_review"},
    "supported": {"reproduced", "under_review"},
    "reproduced": {"under_review"},
    "rejected": {"under_review"},
}


@dataclass(frozen=True)
class Event:
    claim_id: str
    action: str
    actor: str
    rationale: str
    evidence: tuple[str, ...] = ()
    reproduction: str = ""


class Controller:
    """Append-only in-memory event history; save/load explicitly."""
    def __init__(self):
        self._events = []
        self._claims = {}

    def _apply(self, event):
        if not all(isinstance(x, str) and x.strip() for x in
                   (event.claim_id, event.actor, event.rationale)):
            raise ValueError("claim ID, actor and rationale required")
        if any(not isinstance(x, str) or not x.strip() for x in event.evidence):
            raise ValueError("invalid evidence reference")
        if len(set(event.evidence)) != len(event.evidence):
            raise ValueError("duplicate evidence reference")
        if event.action == "proposed":
            if event.claim_id in self._claims:
                raise ValueError("duplicate claim")
            self._claims[event.claim_id] = {
                "statement": event.rationale, "status": "proposed",
                "evidence": (), "reproduction": ""}
        else:
            if event.claim_id not in self._claims:
                raise ValueError("unknown claim")
            claim = self._claims[event.claim_id]
            if event.action not in TRANSITIONS[claim["status"]]:
                raise ValueError("invalid transition")
            if event.action in {"supported", "reproduced"} and not event.evidence:
                raise ValueError("evidence required")
            if event.action == "reproduced" and not event.reproduction.strip():
                raise ValueError("reproduction record required")
            claim.update(status=event.action, evidence=event.evidence,
                         reproduction=event.reproduction)
        self._events.append(event)

    def propose(self, claim_id, statement, actor):
        self._apply(Event(claim_id, "proposed", actor, statement))

    def transition(self, claim_id, action, actor, rationale, evidence=(), reproduction=""):
        if action == "proposed":
            raise ValueError("use propose")
        self._apply(Event(claim_id, action, actor, rationale, tuple(evidence), reproduction))

    def claim(self, claim_id):
        return dict(self._claims[claim_id])

    def history(self):
        return tuple(self._events)

    def save(self, path):
        Path(path).write_text(json.dumps([asdict(e) for e in self._events],
                                        indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("expected event list")
        controller = cls()
        for item in data:
            item = dict(item)
            item["evidence"] = tuple(item.get("evidence", ()))
            controller._apply(Event(**item))
        return controller
