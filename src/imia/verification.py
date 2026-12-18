"""Evidence-gated claim lifecycle; does not assess evidence quality."""
from dataclasses import asdict, dataclass, field

ALLOWED_STATES = {"proposed", "under_review", "supported", "rejected", "reproduced"}

@dataclass
class ClaimRecord:
    claim_id: str
    statement: str
    status: str = "proposed"
    evidence_refs: list[str] = field(default_factory=list)
    reviewer: str | None = None
    rationale: str = ""

    def transition(self, new_status, evidence_refs=None, reviewer=None, rationale=""):
        if new_status not in ALLOWED_STATES:
            raise ValueError(f"unknown status: {new_status}")
        refs = list(evidence_refs or self.evidence_refs)
        if new_status in {"supported", "reproduced"} and not refs:
            raise ValueError("supported/reproduced claims require evidence references")
        self.status, self.evidence_refs = new_status, refs
        self.reviewer, self.rationale = reviewer, rationale

    def to_dict(self):
        return asdict(self)
