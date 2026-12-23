"""M51: bounded, resumable research scheduling; no theorem proving or execution."""
from dataclasses import dataclass, field, asdict
import json
import math

@dataclass(frozen=True)
class Budget:
    max_steps: int = 10
    max_units: int = 100

    def __post_init__(self):
        if type(self.max_steps) is not int or type(self.max_units) is not int or min(self.max_steps, self.max_units) < 1:
            raise ValueError("positive integer limits required")

@dataclass(frozen=True)
class Candidate:
    id: str
    method: str
    cost: int
    evidence: float = 0.0
    gap: float = 0.0
    novelty: float = 0.0
    risk: float = 0.0

    def __post_init__(self):
        if not self.id or not self.method or type(self.cost) is not int or self.cost < 1:
            raise ValueError("invalid candidate")
        if not all(math.isfinite(x) and 0 <= x <= 1 for x in (self.evidence, self.gap, self.novelty, self.risk)):
            raise ValueError("scores must be finite in [0,1]")

    def priority(self):
        return (self.evidence + self.gap + self.novelty - self.risk) / self.cost

@dataclass
class ResearchState:
    pending: list = field(default_factory=list)
    completed: list = field(default_factory=list)
    events: list = field(default_factory=list)

    def enqueue(self, candidate):
        if any(c.id == candidate.id for c in self.pending) or candidate.id in self.completed:
            raise ValueError("duplicate candidate id")
        self.pending.append(candidate)

    def session(self, budget, evaluate):
        """Evaluate only queued candidates. Callback returns evidence metadata, never proof."""
        used = steps = 0
        while self.pending and steps < budget.max_steps:
            eligible = [c for c in self.pending if c.cost <= budget.max_units - used]
            if not eligible:
                break
            c = sorted(eligible, key=lambda x: (-x.priority(), x.id))[0]
            # Charge before callback; failures are recorded and not silently retried.
            used += c.cost
            steps += 1
            try:
                result = evaluate(c)
                if not isinstance(result, dict) or result.get("status") not in ("supported", "rejected", "inconclusive"):
                    raise ValueError("invalid evidence status")
                if not result.get("evidence_ref"):
                    raise ValueError("evidence reference required")
                json.dumps(result, allow_nan=False)
                event = {"id": c.id, "result": result}
            except Exception as exc:
                event = {"id": c.id, "error": type(exc).__name__}
            self.pending.remove(c)
            self.completed.append(c.id)
            self.events.append(event)
        return {"steps": steps, "units": used, "pending": len(self.pending),
                "reason": "queue_empty" if not self.pending else "budget_exhausted"}

    def checkpoint(self):
        return json.dumps({"version": 1, "pending": [asdict(c) for c in self.pending],
                           "completed": self.completed, "events": self.events}, allow_nan=False)

    @classmethod
    def restore(cls, data):
        obj = json.loads(data)
        if obj.get("version") != 1:
            raise ValueError("unsupported checkpoint version")
        state = cls()
        state.completed = list(obj["completed"])
        if len(set(state.completed)) != len(state.completed):
            raise ValueError("duplicate completed id")
        state.events = list(obj["events"])
        for item in obj["pending"]:
            state.enqueue(Candidate(**item))
        return state
