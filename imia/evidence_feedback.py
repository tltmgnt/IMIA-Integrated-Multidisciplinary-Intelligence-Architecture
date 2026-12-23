"""Bounded research execution with caller-supplied probes and feedback."""
from dataclasses import dataclass
from imia.adaptive_selection import select
from imia.governed_agenda import Agenda, Candidate


@dataclass(frozen=True)
class Trial:
    proposal: object
    statement: str
    scope: str


def run(trials, budget, probe):
    """Execute in priority order; record observations, never certify a claim."""
    trials = list(trials)
    ranked = select([t.proposal for t in trials], budget)
    lookup = {t.proposal.identifier: t for t in trials}
    agenda = Agenda(budget)
    results = []
    for p in ranked:
        t = lookup[p.identifier]
        c = Candidate(p.identifier, t.statement, t.scope, p.cost)
        outcome = agenda.evaluate(c, probe)
        results.append({"id": p.identifier, "outcome": outcome})
    return {"spent": agenda.spent, "budget": budget,
            "results": results, "events": agenda.events,
            "assurance": "BLOCKED"}
