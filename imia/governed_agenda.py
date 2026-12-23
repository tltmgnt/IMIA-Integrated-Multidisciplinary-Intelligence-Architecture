"""Bounded, deterministic research agenda prototype; not a proof engine."""
from dataclasses import dataclass, field


@dataclass
class Candidate:
    identifier: str
    statement: str
    scope: str
    cost: int = 1


@dataclass
class Agenda:
    budget: int
    spent: int = 0
    events: list = field(default_factory=list)
    seen: set = field(default_factory=set)

    def __post_init__(self):
        if self.budget < 0:
            raise ValueError("negative budget")

    def evaluate(self, candidate, probe):
        """Run a caller-supplied bounded probe; never promote to theorem."""
        if not candidate.identifier or not candidate.statement or not candidate.scope:
            raise ValueError("explicit identity, statement and scope required")
        if candidate.cost <= 0:
            raise ValueError("positive cost required")
        if candidate.identifier in self.seen:
            self.events.append({"id": candidate.identifier, "decision": "DUPLICATE"})
            return "DUPLICATE"
        if self.spent + candidate.cost > self.budget:
            self.events.append({"id": candidate.identifier, "decision": "BUDGET_STOP"})
            return "BUDGET_STOP"
        self.seen.add(candidate.identifier)
        self.spent += candidate.cost
        try:
            observation = probe(candidate)
        except Exception as exc:
            self.events.append({"id": candidate.identifier, "decision": "PROBE_FAILED",
                                "error": type(exc).__name__})
            raise
        if not isinstance(observation, dict) or observation.get("scope") != candidate.scope:
            self.events.append({"id": candidate.identifier, "decision": "SCOPE_REJECTED"})
            return "SCOPE_REJECTED"
        if observation.get("outcome") not in {"SUPPORTED", "REFUTED", "INCONCLUSIVE"}:
            self.events.append({"id": candidate.identifier, "decision": "INVALID_RESULT"})
            return "INVALID_RESULT"
        decision = observation["outcome"]
        self.events.append({"id": candidate.identifier, "decision": decision,
                            "scope": candidate.scope, "assurance": "BLOCKED"})
        return decision
