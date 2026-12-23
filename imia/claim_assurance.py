"""M58: evidence-linked claim review ledger.

Reviewer identity and independence are asserted, not authenticated. Promotion
means a scoped review decision, not proof of a scientific claim.
"""
from dataclasses import dataclass
import json


@dataclass(frozen=True)
class ClaimEvent:
    claim_id: str
    state: str
    reviewer: str
    reason: str
    evidence: tuple
    scope: str


class ClaimLedger:
    def __init__(self, registry):
        self.registry = registry
        self.db = registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS claim_events (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, claim_id TEXT NOT NULL,
            event TEXT NOT NULL)""")
        self.db.commit()

    def history(self, claim_id):
        rows = self.db.execute(
            "SELECT event FROM claim_events WHERE claim_id=? ORDER BY seq",
            (claim_id,)).fetchall()
        return [ClaimEvent(**{**json.loads(row[0]),
                              "evidence": tuple(json.loads(row[0])["evidence"])})
                for row in rows]

    def _append(self, event):
        with self.db:
            self.db.execute("INSERT INTO claim_events(claim_id,event) VALUES (?,?)",
                            (event.claim_id, json.dumps(event.__dict__)))

    def review(self, claim_id, scope, reviewer, reason, original_id, repeat_id):
        """Record a scoped review only when linked records agree."""
        if not all(isinstance(x, str) and x.strip()
                   for x in (claim_id, scope, reviewer, reason)):
            raise ValueError("explicit claim and review metadata required")
        if self.registry.get(original_id).scope != scope:
            raise ValueError("claim scope must match evidence scope")
        if self.registry.compare(original_id, repeat_id) != "AGREEMENT":
            raise ValueError("matching reproduction evidence required")
        self._append(ClaimEvent(claim_id, "REVIEWED_WITHIN_SCOPE", reviewer,
                                reason, (original_id, repeat_id), scope))

    def revoke(self, claim_id, reviewer, reason):
        if not all(isinstance(x, str) and x.strip()
                   for x in (claim_id, reviewer, reason)):
            raise ValueError("explicit revocation metadata required")
        history = self.history(claim_id)
        if not history or history[-1].state != "REVIEWED_WITHIN_SCOPE":
            raise ValueError("active review required")
        last = history[-1]
        self._append(ClaimEvent(claim_id, "REVOKED", reviewer, reason,
                                last.evidence, last.scope))
