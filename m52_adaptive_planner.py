"""M52: deterministic candidate proposals, not autonomous theorem proving."""
from dataclasses import dataclass
from m51_governed_research import Candidate

@dataclass(frozen=True)
class Gap:
    id: str
    problem_id: str
    statement: str
    evidence_ref: str
    kind: str

    def __post_init__(self):
        if not all(isinstance(x, str) and x.strip() for x in
                   (self.id, self.problem_id, self.statement, self.evidence_ref)):
            raise ValueError("gap provenance and statement required")
        if self.kind not in ("scope", "counterexample", "reproduction"):
            raise ValueError("unknown gap kind")

@dataclass(frozen=True)
class Proposal:
    gap_id: str
    problem_id: str
    hypothesis: str
    method: str
    evidence_ref: str
    estimated_cost: int
    requires_review: bool = True

    def candidate(self):
        return Candidate(self.gap_id + ":" + self.method, self.method,
                         self.estimated_cost, gap=1.0)

STRATEGIES = {
    "scope": ("compare-formal-statement", "construct-intermediate-lemma"),
    "counterexample": ("revise-hypothesis", "search-counterexample"),
    "reproduction": ("independent-reproduction", "inspect-provenance"),
}

def propose(gap, attempted=()):
    """Propose alternatives from a fixed method catalog; never execute them."""
    return tuple(Proposal(gap.id, gap.problem_id,
                          "Investigate: " + gap.statement,
                          method, gap.evidence_ref, 1)
                 for method in STRATEGIES[gap.kind] if method not in attempted)

def schedule(state, proposals, authorized_methods):
    """Only enqueue explicitly authorized methods. Caller owns authorization."""
    for p in proposals:
        if p.method in authorized_methods:
            state.enqueue(p.candidate())
