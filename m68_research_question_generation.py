"""M68: auditable candidate research-question generation.

This module structures caller-supplied research gaps into ranked questions.
It does not autonomously discover facts or certify novelty, truth, or value.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping


DEFAULT_WEIGHTS = {
    "novelty": 0.20,
    "uncertainty": 0.25,
    "feasibility": 0.20,
    "information_gain": 0.35,
}
KINDS = {"evidence_gap", "contradiction", "uncertainty"}


class ResearchQuestionError(ValueError):
    """Raised when a research gap or decision is malformed."""


class ResearchQuestionGenerator:
    """Generate, rank, reject, and persist auditable candidate questions.

    Each input item must provide: id, kind, description, domain, and four
    explicit [0, 1] assessment scores. These scores are supplied by the caller;
    the engine combines them transparently rather than estimating them.
    """

    def __init__(self, database_path: str = ":memory:") -> None:
        self.connection = sqlite3.connect(database_path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS questions (
                question_id TEXT PRIMARY KEY,
                campaign_id TEXT NOT NULL,
                source_id TEXT NOT NULL,
                kind TEXT NOT NULL,
                domain TEXT NOT NULL,
                question TEXT NOT NULL,
                rationale TEXT NOT NULL,
                evidence_needed TEXT NOT NULL,
                source_refs TEXT NOT NULL,
                scores TEXT NOT NULL,
                weights TEXT NOT NULL,
                priority REAL NOT NULL,
                status TEXT NOT NULL,
                rejection_reason TEXT,
                created_at TEXT NOT NULL
            )
        """)
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS events (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                question_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                detail TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        self.connection.commit()

    @staticmethod
    def _validate_item(item: Mapping[str, Any]) -> None:
        required = {"id", "kind", "description", "domain",
                    "novelty", "uncertainty", "feasibility", "information_gain"}
        missing = required - set(item)
        if missing:
            raise ResearchQuestionError(f"Missing fields: {sorted(missing)}")
        if item["kind"] not in KINDS:
            raise ResearchQuestionError(f"kind must be one of {sorted(KINDS)}")
        for key in ("novelty", "uncertainty", "feasibility", "information_gain"):
            value = item[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
                raise ResearchQuestionError(f"{key} must be a number in [0, 1]")
        for key in ("id", "description", "domain"):
            if not isinstance(item[key], str) or not item[key].strip():
                raise ResearchQuestionError(f"{key} must be a non-empty string")

    @staticmethod
    def _question(item: Mapping[str, Any]) -> tuple[str, str]:
        description = item["description"].strip()
        domain = item["domain"].strip()
        if item["kind"] == "contradiction":
            return (f"Under what conditions can the conflicting observations about {description} be reconciled or distinguished in {domain}?",
                    "The source record identifies an apparent conflict; the question seeks discriminating conditions or a reproducible explanation.")
        if item["kind"] == "evidence_gap":
            return (f"What measurement or independent test would establish whether {description} holds in {domain}?",
                    "The source record identifies an evidence deficiency; the question targets a testable evidence requirement.")
        return (f"What additional observation would most reduce uncertainty about {description} in {domain}?",
                "The source record identifies unresolved uncertainty; the question targets an informative observation.")

    def generate(self, campaign_id: str, unresolved_items: Iterable[Mapping[str, Any]],
                 weights: Mapping[str, float] | None = None) -> list[dict[str, Any]]:
        if not isinstance(campaign_id, str) or not campaign_id.strip():
            raise ResearchQuestionError("campaign_id must be non-empty")
        chosen_weights = dict(DEFAULT_WEIGHTS if weights is None else weights)
        if set(chosen_weights) != set(DEFAULT_WEIGHTS):
            raise ResearchQuestionError("weights must contain exactly " + ", ".join(DEFAULT_WEIGHTS))
        for key, value in chosen_weights.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
                raise ResearchQuestionError(f"weight {key} must be non-negative")
        total = sum(chosen_weights.values())
        if total <= 0:
            raise ResearchQuestionError("at least one weight must be positive")
        normalized = {key: value / total for key, value in chosen_weights.items()}

        results = []
        now = datetime.now(timezone.utc).isoformat()
        for item in unresolved_items:
            self._validate_item(item)
            question, rationale = self._question(item)
            scores = {key: float(item[key]) for key in DEFAULT_WEIGHTS}
            priority = sum(scores[key] * normalized[key] for key in normalized)
            qid = "m68-" + uuid.uuid4().hex
            evidence_needed = item.get("evidence_needed", [])
            source_refs = item.get("source_refs", [])
            if not isinstance(evidence_needed, list) or not all(isinstance(x, str) for x in evidence_needed):
                raise ResearchQuestionError("evidence_needed must be a list of strings")
            if not isinstance(source_refs, list) or not all(isinstance(x, str) for x in source_refs):
                raise ResearchQuestionError("source_refs must be a list of strings")
            record = {
                "question_id": qid, "campaign_id": campaign_id, "source_id": item["id"],
                "kind": item["kind"], "domain": item["domain"], "question": question,
                "rationale": rationale, "evidence_needed": evidence_needed,
                "source_refs": source_refs, "scores": scores, "weights": normalized,
                "priority": priority, "status": "CANDIDATE", "rejection_reason": None,
            }
            self.connection.execute("""
                INSERT INTO questions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (qid, campaign_id, item["id"], item["kind"], item["domain"], question,
                  rationale, json.dumps(evidence_needed), json.dumps(source_refs),
                  json.dumps(scores, sort_keys=True), json.dumps(normalized, sort_keys=True),
                  priority, "CANDIDATE", None, now))
            self._event(qid, "GENERATED", {"source_id": item["id"], "priority": priority}, now)
            results.append(record)
        self.connection.commit()
        return sorted(results, key=lambda x: (-x["priority"], x["question_id"]))

    def reject(self, question_id: str, reason: str) -> dict[str, Any]:
        if not isinstance(reason, str) or not reason.strip():
            raise ResearchQuestionError("rejection reason must be non-empty")
        row = self.connection.execute("SELECT status FROM questions WHERE question_id=?", (question_id,)).fetchone()
        if row is None:
            raise ResearchQuestionError("unknown question_id")
        if row["status"] != "CANDIDATE":
            raise ResearchQuestionError("only candidate questions can be rejected")
        now = datetime.now(timezone.utc).isoformat()
        self.connection.execute("UPDATE questions SET status='REJECTED', rejection_reason=? WHERE question_id=?",
                                (reason.strip(), question_id))
        self._event(question_id, "REJECTED", {"reason": reason.strip()}, now)
        self.connection.commit()
        return self.get(question_id)

    def get(self, question_id: str) -> dict[str, Any]:
        row = self.connection.execute("SELECT * FROM questions WHERE question_id=?", (question_id,)).fetchone()
        if row is None:
            raise ResearchQuestionError("unknown question_id")
        result = dict(row)
        for key in ("evidence_needed", "source_refs", "scores", "weights"):
            result[key] = json.loads(result[key])
        return result

    def list_questions(self, campaign_id: str | None = None) -> list[dict[str, Any]]:
        if campaign_id is None:
            rows = self.connection.execute("SELECT question_id FROM questions ORDER BY priority DESC, question_id")
        else:
            rows = self.connection.execute("SELECT question_id FROM questions WHERE campaign_id=? ORDER BY priority DESC, question_id", (campaign_id,))
        return [self.get(row["question_id"]) for row in rows]

    def history(self, question_id: str | None = None) -> list[dict[str, Any]]:
        if question_id is None:
            rows = self.connection.execute("SELECT * FROM events ORDER BY sequence")
        else:
            rows = self.connection.execute("SELECT * FROM events WHERE question_id=? ORDER BY sequence", (question_id,))
        return [{**dict(row), "detail": json.loads(row["detail"])} for row in rows]

    def _event(self, question_id: str, event_type: str, detail: dict[str, Any], now: str) -> None:
        self.connection.execute("INSERT INTO events(question_id,event_type,detail,created_at) VALUES (?,?,?,?)",
                                (question_id, event_type, json.dumps(detail, sort_keys=True), now))

    def close(self) -> None:
        self.connection.close()
