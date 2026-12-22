"""Evidence-driven, governed adaptation of research portfolio recommendations.

Consumes a verifiable Milestone 27 report, adjusts only declared scoring
dimensions by bounded policy increments, then delegates allocation to the
existing ResearchPortfolioOptimizer. It never commits funds or launches work.
"""
import hashlib
import json
import math
import sqlite3
import uuid
from datetime import datetime, timezone

from .research_portfolio_optimizer import ResearchPortfolioOptimizer, DIMENSIONS


class PortfolioAdaptationError(ValueError):
    """Invalid synthesis report, adaptation policy, or portfolio input."""


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise PortfolioAdaptationError("values must be finite JSON-compatible data")


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _unit(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 1.0:
        raise PortfolioAdaptationError(field + " must be between 0 and 1")
    return float(value)


class EvidenceDrivenPortfolioAdapter:
    GENESIS = "0" * 64
    DEFAULT_POLICY = {
        "contradiction_urgency_delta": 0.15,
        "contradiction_information_gain_delta": 0.10,
        "replication_evidence_gap_delta": 0.10,
        "replication_urgency_delta": 0.05,
        "agreement_evidence_gap_delta": -0.05,
        "max_absolute_delta_per_dimension": 0.20,
    }

    def __init__(self, path=":memory:", optimizer=None):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS portfolio_adaptations(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, adaptation_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS portfolio_adaptations_no_update
        BEFORE UPDATE ON portfolio_adaptations BEGIN SELECT RAISE(ABORT,'append-only adaptation ledger'); END;
        CREATE TRIGGER IF NOT EXISTS portfolio_adaptations_no_delete
        BEFORE DELETE ON portfolio_adaptations BEGIN SELECT RAISE(ABORT,'append-only adaptation ledger'); END;
        """)
        self.db.commit()
        self.optimizer = optimizer or ResearchPortfolioOptimizer()

    @staticmethod
    def _text(value, field):
        if not isinstance(value, str) or not value.strip():
            raise PortfolioAdaptationError(field + " must be non-empty text")
        return value.strip()

    @staticmethod
    def _validate_synthesis(report):
        if not isinstance(report, dict) or report.get("schema") != "imia.cross-campaign-knowledge-synthesis/1.0":
            raise PortfolioAdaptationError("Milestone 27 synthesis report required")
        required = ("report_id", "previous_hash", "record_hash", "proposition_syntheses",
                    "unresolved_gap_feedback", "controls")
        if any(k not in report for k in required):
            raise PortfolioAdaptationError("synthesis report is missing audit or synthesis fields")
        body = {k:v for k,v in report.items() if k not in {"previous_hash", "record_hash"}}
        if not isinstance(report["previous_hash"], str) or len(report["previous_hash"]) != 64:
            raise PortfolioAdaptationError("invalid synthesis previous_hash")
        expected = _digest({"report":body,"previous_hash":report["previous_hash"]})
        if report["record_hash"] != expected:
            raise PortfolioAdaptationError("synthesis report hash verification failed")
        controls = report["controls"]
        if not isinstance(controls, dict) or controls.get("portfolio_updated") is not False:
            raise PortfolioAdaptationError("synthesis report must be advisory and not already update portfolio")
        if not isinstance(report["proposition_syntheses"], list) or not isinstance(report["unresolved_gap_feedback"], list):
            raise PortfolioAdaptationError("synthesis report collections must be lists")
        return body

    @classmethod
    def _policy(cls, policy):
        merged = dict(cls.DEFAULT_POLICY)
        if policy is not None:
            if not isinstance(policy, dict) or set(policy) - set(merged):
                raise PortfolioAdaptationError("policy contains unsupported fields")
            merged.update(policy)
        for key, value in merged.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                raise PortfolioAdaptationError("policy."+key+" must be a finite number")
            if key == "max_absolute_delta_per_dimension" and not 0 < float(value) <= 1:
                raise PortfolioAdaptationError("maximum delta must be greater than 0 and at most 1")
        for key in merged:
            if key != "max_absolute_delta_per_dimension" and abs(float(merged[key])) > float(merged["max_absolute_delta_per_dimension"]):
                raise PortfolioAdaptationError("policy delta exceeds declared maximum")
        return merged

    def adapt(self, *, synthesis_report, projects, portfolio_id, budget, weights,
              policy=None, max_projects_per_domain=None, preregistered_policy=None, now=None):
        source = self._validate_synthesis(synthesis_report)
        adjustments = self._policy(policy)
        if not isinstance(projects, list) or not projects:
            raise PortfolioAdaptationError("projects must be a non-empty list")
        proposition_status = {}
        for group in source["proposition_syntheses"]:
            if not isinstance(group, dict) or not isinstance(group.get("proposition_key"), str):
                raise PortfolioAdaptationError("invalid proposition synthesis entry")
            proposition_status[group["proposition_key"]] = group.get("status")
        gap_ids = {x.get("gap_id") for x in source["unresolved_gap_feedback"] if isinstance(x, dict)}
        updated, changes = [], []
        seen = set()
        for project in projects:
            if not isinstance(project, dict):
                raise PortfolioAdaptationError("each project must be an object")
            pid = self._text(project.get("project_id"), "project_id")
            if pid in seen:
                raise PortfolioAdaptationError("project IDs must be unique")
            seen.add(pid)
            keys = project.get("proposition_keys", [])
            project_gaps = project.get("gap_ids", [])
            if not isinstance(keys, list) or any(not isinstance(x, str) for x in keys):
                raise PortfolioAdaptationError("proposition_keys must be strings")
            if not isinstance(project_gaps, list) or any(not isinstance(x, str) for x in project_gaps):
                raise PortfolioAdaptationError("gap_ids must be strings")
            linked = {k:proposition_status[k] for k in sorted(set(keys)) if k in proposition_status}
            contradiction = any(v == "CONTRADICTORY_OBSERVATIONS" for v in linked.values())
            replication = any(v in {"AGREEMENT_INSUFFICIENT_INDEPENDENCE","MIXED_OR_UNRESOLVED"} for v in linked.values())
            agreement = any(v == "CROSS_SOURCE_AGREEMENT" for v in linked.values())
            matched_gaps = sorted(set(project_gaps) & gap_ids)
            deltas = {d:0.0 for d in DIMENSIONS}
            reasons = []
            if contradiction:
                deltas["urgency"] += adjustments["contradiction_urgency_delta"]
                deltas["information_gain"] += adjustments["contradiction_information_gain_delta"]
                reasons.append("LINKED_CONTRADICTION_REQUIRES_RESOLUTION")
            if replication or matched_gaps:
                deltas["evidence_gap"] += adjustments["replication_evidence_gap_delta"]
                deltas["urgency"] += adjustments["replication_urgency_delta"]
                reasons.append("LINKED_REPLICATION_OR_EVIDENCE_GAP")
            if agreement and not contradiction and not replication:
                deltas["evidence_gap"] += adjustments["agreement_evidence_gap_delta"]
                reasons.append("LINKED_CROSS_SOURCE_AGREEMENT")
            normalized = dict(project)
            normalized.pop("proposition_keys", None)
            normalized.pop("gap_ids", None)
            before_after = {}
            for dimension in DIMENSIONS:
                before = _unit(project.get(dimension), dimension+" for "+pid)
                delta = max(-adjustments["max_absolute_delta_per_dimension"],
                            min(adjustments["max_absolute_delta_per_dimension"], deltas[dimension]))
                after = min(1.0, max(0.0, before + delta))
                normalized[dimension] = after
                if delta:
                    before_after[dimension] = {"before":before,"delta":delta,"after":after}
            updated.append(normalized)
            changes.append({"project_id":pid,"linked_proposition_statuses":linked,
                "matched_gap_ids":matched_gaps,"adjustments":before_after,
                "rationale":reasons or ["NO_LINKED_SYNTHESIS_SIGNAL"]})
        portfolio = self.optimizer.optimize(portfolio_id=portfolio_id, projects=updated,
            budget=budget, weights=weights, max_projects_per_domain=max_projects_per_domain,
            preregistered_policy=preregistered_policy, now=now)
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise PortfolioAdaptationError("now must be timezone-aware")
        adaptation = {"schema":"imia.evidence-driven-portfolio-adaptation/1.0",
            "adaptation_id":str(uuid.uuid4()),"synthesis_report_id":source["report_id"],
            "synthesis_record_hash":synthesis_report["record_hash"],
            "portfolio_report_id":portfolio["report_id"],"project_adjustments":changes,
            "adapted_projects":updated,"portfolio_report":portfolio,
            "governance":{"decision":"HUMAN_REVIEW_AND_RESOURCE_AUTHORIZATION_REQUIRED",
                "resources_committed":False,"projects_started":False,
                "claim_state_changed":False,"evidence_state_changed":False},
            "policy":adjustments,"created_at":timestamp.astimezone(timezone.utc).isoformat(),
            "epistemic_limits":[
                "Adaptation is a policy-driven heuristic; deltas are not learned causal effects.",
                "Synthesis report integrity is checked against its supplied hash chain link, but source identity and ledger origin are not authenticated here.",
                "Project-to-proposition and project-to-gap links are caller-declared.",
                "The underlying portfolio optimizer is greedy and not guaranteed globally optimal.",
                "No money is committed, research launched, or scientific state changed.",
                "Human review and resource authorization remain mandatory."
            ]}
        _canonical(adaptation)
        row=self.db.execute("SELECT record_hash FROM portfolio_adaptations ORDER BY seq DESC LIMIT 1").fetchone()
        previous=row[0] if row else self.GENESIS
        record_hash=_digest({"report":adaptation,"previous_hash":previous})
        with self.db:
            self.db.execute("INSERT INTO portfolio_adaptations(adaptation_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                (adaptation["adaptation_id"],_canonical(adaptation),previous,record_hash,adaptation["created_at"]))
        return {**adaptation,"previous_hash":previous,"record_hash":record_hash}

    def verify_ledger(self):
        previous,checked=self.GENESIS,0
        for raw,prev,stored in self.db.execute("SELECT report_json,previous_hash,record_hash FROM portfolio_adaptations ORDER BY seq"):
            if prev!=previous or _digest({"report":json.loads(raw),"previous_hash":prev})!=stored:
                return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous,checked=stored,checked+1
        return {"valid":True,"records_checked":checked,"head_hash":previous}

    def close(self):
        self.db.close()
        self.optimizer.close()
