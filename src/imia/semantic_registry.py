"""Versioned semantic review history and conservative acceptance gate."""
from dataclasses import asdict
import json
from pathlib import Path
from .semantic_review import SemanticReview, review_status
from .statement_correspondence import StatementStructure


class ReviewRegistry:
    """Append-only in-memory history with explicit JSON snapshot persistence."""
    def __init__(self):
        self._records = []

    def append(self, review: SemanticReview, *, supersedes: int | None = None) -> int:
        if supersedes is not None:
            if type(supersedes) is not int or not 0 <= supersedes < len(self._records):
                raise ValueError("unknown superseded record")
            previous = self._records[supersedes]["review"]
            if previous.obligation_id != review.obligation_id:
                raise ValueError("cannot supersede another obligation")
            if any(r["supersedes"] == supersedes for r in self._records):
                raise ValueError("record already superseded")
        self._records.append({"review": review, "supersedes": supersedes})
        return len(self._records) - 1

    def assess(self, obligation_id, original, formal):
        relevant = [(i, r) for i, r in enumerate(self._records)
                    if r["review"].obligation_id == obligation_id]
        superseded = {r["supersedes"] for _, r in relevant}
        active = [(i, r) for i, r in relevant if i not in superseded]
        statuses = [review_status(r["review"], obligation_id, original, formal)
                    for _, r in active]
        current = [s for s in statuses if s != "STALE"]
        if not active:
            status = "MISSING"
        elif not current:
            status = "STALE"
        elif len(set(current)) > 1:
            status = "CONFLICT"
        else:
            status = current[0]
        # Conservative: any stale active review also blocks acceptance.
        if status == "ACCEPTED" and "STALE" in statuses:
            status = "STALE"
        return {"status": status, "semantic_gate_passed": status == "ACCEPTED",
                "active_record_ids": [i for i, _ in active],
                "proof_validity": "NOT_ASSESSED"}

    def save(self, path):
        records = [{"review": asdict(r["review"]), "supersedes": r["supersedes"]}
                   for r in self._records]
        Path(path).write_text(json.dumps({"version": 1, "records": records}, indent=2),
                              encoding="utf-8")

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("version") != 1 or not isinstance(data.get("records"), list):
            raise ValueError("unsupported registry format")
        registry = cls()
        for record in data["records"]:
            r = dict(record["review"])
            for key in ("original", "formal"):
                s = dict(r[key])
                for field in ("definitions", "quantifiers", "assumptions"):
                    s[field] = tuple(s[field])
                r[key] = StatementStructure(**s)
            r["unresolved"] = tuple(r["unresolved"])
            registry.append(SemanticReview(**r), supersedes=record["supersedes"])
        return registry
