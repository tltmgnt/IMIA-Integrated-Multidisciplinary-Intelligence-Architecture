"""M69: persistent, budget-governed open-ended research loop.

The loop coordinates injected stage runners. It does not itself discover facts,
execute scientific experiments, authenticate evidence, or promote claims.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Mapping


STAGES = ("QUESTION", "HYPOTHESIS", "EXPERIMENT_DESIGN", "EXECUTION", "EVIDENCE_REVIEW")
TERMINAL_EVIDENCE = {"SUPPORTED_IN_TESTED_CONDITIONS", "CONTRADICTED_IN_TESTED_CONDITIONS"}
VALID_EVIDENCE = TERMINAL_EVIDENCE | {"INCONCLUSIVE", "UNVERIFIED", "INSUFFICIENT_EVIDENCE"}
STOP_REASONS = {"BUDGET_EXHAUSTED", "MAX_CYCLES", "EVIDENCE_RESOLVED", "RUNNER_ERROR", "POLICY_STOP"}


class ResearchLoopError(ValueError):
    """Invalid policy, state, or stage output."""


@dataclass(frozen=True)
class LoopPolicy:
    max_cycles: int = 3
    max_execution_units: int = 25
    max_stage_calls: int = 15
    stop_on_runner_error: bool = True
    stop_on_terminal_evidence: bool = True

    def validate(self) -> None:
        for name in ("max_cycles", "max_execution_units", "max_stage_calls"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ResearchLoopError(f"{name} must be a positive integer")


class OpenEndedResearchLoop:
    """Run bounded iterations of an open-ended research process.

    runner(stage, context) must return a mapping containing:
      - result: arbitrary JSON-serializable stage output
      - execution_units: non-negative integer cost charged to the campaign
    EVIDENCE_REVIEW must additionally return evidence_status from VALID_EVIDENCE.
    Each stage result is recorded before the next stage is invoked.
    """

    def __init__(self, database_path: str = ":memory:") -> None:
        self.db = sqlite3.connect(database_path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS campaigns (
            campaign_id TEXT PRIMARY KEY, status TEXT NOT NULL,
            cycles INTEGER NOT NULL, execution_units INTEGER NOT NULL,
            stage_calls INTEGER NOT NULL, stop_reason TEXT,
            evidence_status TEXT NOT NULL, context TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        )""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS stage_events (
            sequence INTEGER PRIMARY KEY AUTOINCREMENT,
            campaign_id TEXT NOT NULL, cycle INTEGER NOT NULL,
            stage TEXT NOT NULL, status TEXT NOT NULL,
            execution_units INTEGER NOT NULL, output TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        self.db.commit()

    def create(self, campaign_id: str | None = None,
               initial_context: Mapping[str, Any] | None = None) -> dict[str, Any]:
        cid = campaign_id or "m69-" + uuid.uuid4().hex
        if not isinstance(cid, str) or not cid.strip():
            raise ResearchLoopError("campaign_id must be non-empty")
        if self.db.execute("SELECT 1 FROM campaigns WHERE campaign_id=?", (cid,)).fetchone():
            raise ResearchLoopError("campaign already exists")
        context = dict(initial_context or {})
        self._json(context)
        now = self._now()
        self.db.execute("""INSERT INTO campaigns VALUES (?,?,?,?,?,?,?,?,?,?)""",
                        (cid, "READY", 0, 0, 0, None, "UNVERIFIED",
                         json.dumps(context, sort_keys=True), now, now))
        self.db.commit()
        return self.get(cid)

    def run(self, campaign_id: str, runner: Callable[[str, dict[str, Any]], Mapping[str, Any]],
            policy: LoopPolicy = LoopPolicy()) -> dict[str, Any]:
        policy.validate()
        campaign = self.get(campaign_id)
        if campaign["status"] in {"STOPPED", "PAUSED"}:
            raise ResearchLoopError("campaign is not runnable; create a new campaign to resume with a changed policy")
        if not callable(runner):
            raise ResearchLoopError("runner must be callable")
        self._set(campaign_id, status="RUNNING", stop_reason=None)
        while True:
            campaign = self.get(campaign_id)
            reason = self._budget_reason(campaign, policy)
            if reason:
                return self._stop(campaign_id, reason)
            cycle = campaign["cycles"] + 1
            for stage in STAGES:
                campaign = self.get(campaign_id)
                reason = self._budget_reason(campaign, policy)
                if reason:
                    return self._stop(campaign_id, reason)
                try:
                    raw = runner(stage, dict(campaign["context"]))
                    if not isinstance(raw, Mapping):
                        raise ResearchLoopError("runner output must be a mapping")
                    units = raw.get("execution_units")
                    if isinstance(units, bool) or not isinstance(units, int) or units < 0:
                        raise ResearchLoopError("execution_units must be a non-negative integer")
                    result = raw.get("result")
                    self._json(result)
                    evidence = campaign["evidence_status"]
                    if stage == "EVIDENCE_REVIEW":
                        evidence = raw.get("evidence_status")
                        if evidence not in VALID_EVIDENCE:
                            raise ResearchLoopError("EVIDENCE_REVIEW must return a valid evidence_status")
                    updated_context = dict(campaign["context"])
                    updated_context[stage.lower()] = result
                    self._record(campaign_id, cycle, stage, "COMPLETED", units, result)
                    self._set(campaign_id, execution_units=campaign["execution_units"] + units,
                              stage_calls=campaign["stage_calls"] + 1,
                              evidence_status=evidence, context=updated_context)
                except Exception as exc:
                    self._record(campaign_id, cycle, stage, "FAILED", 0,
                                 {"error_type": type(exc).__name__, "message": str(exc)})
                    self._set(campaign_id, stage_calls=campaign["stage_calls"] + 1)
                    if policy.stop_on_runner_error:
                        return self._stop(campaign_id, "RUNNER_ERROR")
                    return self._pause(campaign_id, "RUNNER_ERROR")
                campaign = self.get(campaign_id)
                reason = self._budget_reason(campaign, policy)
                if reason:
                    return self._stop(campaign_id, reason)
            self._set(campaign_id, cycles=cycle)
            campaign = self.get(campaign_id)
            if policy.stop_on_terminal_evidence and campaign["evidence_status"] in TERMINAL_EVIDENCE:
                return self._stop(campaign_id, "EVIDENCE_RESOLVED")
            if cycle >= policy.max_cycles:
                return self._stop(campaign_id, "MAX_CYCLES")

    def get(self, campaign_id: str) -> dict[str, Any]:
        row = self.db.execute("SELECT * FROM campaigns WHERE campaign_id=?", (campaign_id,)).fetchone()
        if row is None:
            raise ResearchLoopError("unknown campaign")
        result = dict(row)
        result["context"] = json.loads(result["context"])
        return result

    def history(self, campaign_id: str) -> list[dict[str, Any]]:
        rows = self.db.execute("SELECT * FROM stage_events WHERE campaign_id=? ORDER BY sequence",
                               (campaign_id,))
        return [{**dict(row), "output": json.loads(row["output"])} for row in rows]

    def _budget_reason(self, c: dict[str, Any], p: LoopPolicy) -> str | None:
        if c["execution_units"] >= p.max_execution_units or c["stage_calls"] >= p.max_stage_calls:
            return "BUDGET_EXHAUSTED"
        if c["cycles"] >= p.max_cycles:
            return "MAX_CYCLES"
        return None

    def _record(self, cid: str, cycle: int, stage: str, status: str,
                units: int, output: Any) -> None:
        self.db.execute("""INSERT INTO stage_events
            (campaign_id,cycle,stage,status,execution_units,output,created_at)
            VALUES (?,?,?,?,?,?,?)""",
            (cid, cycle, stage, status, units, json.dumps(output, sort_keys=True), self._now()))
        self.db.commit()

    def _set(self, cid: str, **values: Any) -> None:
        allowed = {"status", "cycles", "execution_units", "stage_calls", "stop_reason",
                   "evidence_status", "context"}
        if set(values) - allowed:
            raise ResearchLoopError("unsupported campaign update")
        values["updated_at"] = self._now()
        if "context" in values:
            values["context"] = json.dumps(values["context"], sort_keys=True)
        clause = ", ".join(f"{key}=?" for key in values)
        self.db.execute(f"UPDATE campaigns SET {clause} WHERE campaign_id=?",
                        (*values.values(), cid))
        self.db.commit()

    def _stop(self, cid: str, reason: str) -> dict[str, Any]:
        self._set(cid, status="STOPPED", stop_reason=reason)
        return self.get(cid)

    def _pause(self, cid: str, reason: str) -> dict[str, Any]:
        self._set(cid, status="PAUSED", stop_reason=reason)
        return self.get(cid)

    @staticmethod
    def _json(value: Any) -> None:
        try:
            json.dumps(value)
        except (TypeError, ValueError) as exc:
            raise ResearchLoopError("stage data must be JSON-serializable") from exc

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def close(self) -> None:
        self.db.close()
