"""Auditable discovery and prioritization of candidate research directions.

Uses structured unresolved gaps, cross-disciplinary links, and contradiction
signals. It generates bounded candidate prompts from declared metadata; it
does not perform semantic discovery, adjudicate truth, or authorize research.
"""
import hashlib
import json
import math
import re
import sqlite3
import uuid
from datetime import datetime, timezone


class ResearchOpportunityError(ValueError):
    """Invalid opportunity discovery input."""


DIMENSIONS = ("novelty", "impact", "information_gain", "feasibility", "evidence_gap", "urgency")
GENESIS = "0" * 64


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise ResearchOpportunityError("values must be finite JSON-compatible data")


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ResearchOpportunityError(field + " must be non-empty text")
    return value.strip()


def _unit(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or not 0 <= value <= 1:
        raise ResearchOpportunityError(field + " must be between 0 and 1")
    return float(value)


def _tokens(value):
    return " ".join(re.findall(r"[a-z0-9]+", value.lower()))


class ResearchDirectionOpportunityGenerator:
    GENESIS = GENESIS

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS research_opportunity_reports(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS opportunity_reports_no_update
        BEFORE UPDATE ON research_opportunity_reports BEGIN SELECT RAISE(ABORT,'append-only opportunity ledger'); END;
        CREATE TRIGGER IF NOT EXISTS opportunity_reports_no_delete
        BEFORE DELETE ON research_opportunity_reports BEGIN SELECT RAISE(ABORT,'append-only opportunity ledger'); END;
        """)
        self.db.commit()

    @staticmethod
    def _weights(weights):
        if not isinstance(weights, dict) or set(weights) != set(DIMENSIONS):
            raise ResearchOpportunityError("scoring_weights must define all six dimensions")
        clean = {d:_unit(weights[d], "scoring_weights."+d) for d in DIMENSIONS}
        if not math.isclose(sum(clean.values()), 1.0, abs_tol=1e-9):
            raise ResearchOpportunityError("scoring_weights must sum to 1")
        return clean

    @staticmethod
    def _score(metrics, weights, risk, cost):
        benefit = sum(weights[d] * metrics[d] for d in DIMENSIONS)
        utility = benefit * (1.0-risk)
        return {"weighted_benefit":benefit,"risk_adjusted_utility":utility,
                "utility_per_cost":utility/cost}

    @staticmethod
    def _source_list(value, field):
        if not isinstance(value, list) or any(not isinstance(x, str) or not x.strip() for x in value):
            raise ResearchOpportunityError(field + " must be a list of non-empty strings")
        return sorted(set(x.strip() for x in value))

    def discover(self, *, discovery_id, unresolved_gaps, cross_disciplinary_connections=None,
                 contradiction_findings=None, existing_directions=None, scoring_weights,
                 max_directions=25, now=None):
        discovery_id = _text(discovery_id, "discovery_id")
        weights = self._weights(scoring_weights)
        if isinstance(max_directions, bool) or not isinstance(max_directions, int) or max_directions < 1:
            raise ResearchOpportunityError("max_directions must be a positive integer")
        gaps = unresolved_gaps
        links = cross_disciplinary_connections or []
        contradictions = contradiction_findings or []
        existing = existing_directions or []
        for collection, name in ((gaps,"unresolved_gaps"),(links,"cross_disciplinary_connections"),
                                 (contradictions,"contradiction_findings"),(existing,"existing_directions")):
            if not isinstance(collection, list):
                raise ResearchOpportunityError(name + " must be a list")

        candidates = []
        def add_candidate(*, source_type, source_id, question, rationale, disciplines,
                          source_refs, metrics, risk, cost, assumptions=None):
            question = _text(question, "candidate question")
            rationale = _text(rationale, "candidate rationale")
            disciplines = self._source_list(disciplines, "disciplines")
            if not disciplines:
                raise ResearchOpportunityError("candidate must name at least one discipline")
            refs = self._source_list(source_refs, "source_refs")
            if not refs:
                raise ResearchOpportunityError("candidate must retain at least one source reference")
            if not isinstance(metrics, dict) or set(metrics) != set(DIMENSIONS):
                raise ResearchOpportunityError("candidate metrics must define all six dimensions")
            clean_metrics = {d:_unit(metrics[d], "metrics."+d) for d in DIMENSIONS}
            risk = _unit(risk, "risk")
            if isinstance(cost, bool) or not isinstance(cost, (int,float)) or not math.isfinite(float(cost)) or cost <= 0:
                raise ResearchOpportunityError("estimated_cost must be finite and positive")
            assumptions = assumptions or []
            assumptions = self._source_list(assumptions, "assumptions")
            score = self._score(clean_metrics, weights, risk, float(cost))
            signature = _tokens(question)
            candidates.append({"candidate_id":str(uuid.uuid4()),"source_type":source_type,
                "source_id":source_id,"research_question":question,"rationale":rationale,
                "disciplines":disciplines,"source_refs":refs,"metrics":clean_metrics,
                "risk":risk,"estimated_cost":float(cost),"assumptions":assumptions,
                **score,"execution_status":"PROPOSED_NOT_AUTHORIZED",
                "_signature":signature})

        for gap in gaps:
            if not isinstance(gap, dict):
                raise ResearchOpportunityError("each unresolved gap must be an object")
            gid = _text(gap.get("gap_id"), "gap_id")
            question = gap.get("research_question") or ("What experiment or analysis could resolve: " + _text(gap.get("description"), "gap description") + "?")
            disciplines = gap.get("disciplines", [])
            add_candidate(source_type="UNRESOLVED_EVIDENCE_GAP",source_id=gid,
                question=question,rationale=gap.get("rationale") or gap.get("description"),
                disciplines=disciplines,source_refs=gap.get("source_refs", [gid]),
                metrics=gap.get("metrics"),risk=gap.get("risk"),cost=gap.get("estimated_cost"),
                assumptions=gap.get("assumptions",[]))

        for link in links:
            if not isinstance(link, dict):
                raise ResearchOpportunityError("each cross-disciplinary connection must be an object")
            lid = _text(link.get("connection_id") or link.get("concept_tag"), "connection_id")
            tag = _text(link.get("concept_tag"), "concept_tag")
            disciplines = link.get("disciplines", [])
            question = link.get("research_question") or ("Does the shared concept '" + tag + "' define a testable mechanism connecting " + " and ".join(disciplines) + "?")
            rationale = link.get("rationale") or ("A declared shared concept connects multiple disciplines; test whether the relationship survives a common operational definition.")
            add_candidate(source_type="CROSS_DISCIPLINARY_CONNECTION",source_id=lid,
                question=question,rationale=rationale,disciplines=disciplines,
                source_refs=link.get("source_refs", link.get("claim_ids", [lid])),
                metrics=link.get("metrics"),risk=link.get("risk"),cost=link.get("estimated_cost"),
                assumptions=link.get("assumptions",["Shared concept tags are caller-declared and may not imply a causal mechanism."]))

        for finding in contradictions:
            if not isinstance(finding, dict):
                raise ResearchOpportunityError("each contradiction finding must be an object")
            fid = _text(finding.get("finding_id"), "finding_id")
            question = finding.get("research_question") or ("Which competing explanation best accounts for the contradictory observations in " + fid + "?")
            add_candidate(source_type="CONTRADICTION_RESOLUTION",source_id=fid,
                question=question,rationale=finding.get("rationale") or finding.get("description") or "A structured contradiction requires discriminating evidence.",
                disciplines=finding.get("disciplines",[]),source_refs=finding.get("source_refs", [fid]),
                metrics=finding.get("metrics"),risk=finding.get("risk"),cost=finding.get("estimated_cost"),
                assumptions=finding.get("assumptions",[]))

        # Exact normalized question matches are duplicates; retain all source provenance.
        deduped = {}
        for candidate in candidates:
            signature = candidate["_signature"]
            if not signature:
                raise ResearchOpportunityError("candidate question must contain searchable text")
            if signature not in deduped:
                deduped[signature] = candidate
            else:
                prior = deduped[signature]
                prior["source_refs"] = sorted(set(prior["source_refs"] + candidate["source_refs"]))
                prior["source_ids"] = sorted(set(prior.get("source_ids", [prior["source_id"]]) + [candidate["source_id"]]))
                prior["source_types"] = sorted(set(prior.get("source_types", [prior["source_type"]]) + [candidate["source_type"]]))

        existing_signatures = set()
        for item in existing:
            if not isinstance(item, dict):
                raise ResearchOpportunityError("existing directions must be objects")
            existing_signatures.add(_tokens(_text(item.get("research_question"), "existing research_question")))
        ranked = []
        suppressed = []
        for item in deduped.values():
            item.pop("_signature", None)
            if _tokens(item["research_question"]) in existing_signatures:
                suppressed.append({"source_id":item["source_id"],"reason":"DUPLICATES_EXISTING_DIRECTION"})
            else:
                ranked.append(item)
        ranked.sort(key=lambda x:(-x["utility_per_cost"],-x["risk_adjusted_utility"],
                                  -x["metrics"]["information_gain"],x["estimated_cost"],x["research_question"]))
        for i, item in enumerate(ranked, 1):
            item["rank"] = i
            item["recommendation"] = "PRIORITIZE_FOR_HUMAN_REVIEW" if i <= max_directions else "RETAINED_BELOW_DISPLAY_CUTOFF"
        selected = ranked[:max_directions]
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise ResearchOpportunityError("now must be timezone-aware")
        created = timestamp.astimezone(timezone.utc).isoformat()
        report = {"schema":"imia.research-direction-opportunity-discovery/1.0",
            "report_id":str(uuid.uuid4()),"discovery_id":discovery_id,"created_at":created,
            "input_counts":{"unresolved_gaps":len(gaps),"cross_disciplinary_connections":len(links),
                "contradiction_findings":len(contradictions),"existing_directions":len(existing)},
            "candidate_count_before_deduplication":len(candidates),
            "unique_candidate_count":len(deduped),"duplicate_existing_count":len(suppressed),
            "ranked_direction_count":len(ranked),"directions":selected,
            "below_display_cutoff":ranked[max_directions:],"suppressed_duplicates":suppressed,
            "scoring":{"weights":weights,"method":"WEIGHTED_DECLARED_METRICS_X_(1-RISK)_DIVIDED_BY_ESTIMATED_COST",
                "scores_are_heuristic":True},
            "governance":{"decision":"HUMAN_REVIEW_AND_AUTHORIZATION_REQUIRED",
                "research_started":False,"resources_committed":False,"experiment_executed":False,
                "hypothesis_accepted":False,"claim_state_changed":False,"evidence_state_changed":False},
            "epistemic_limits":[
                "Candidate generation uses structured caller-provided metadata and transparent templates; it is not autonomous semantic literature discovery.",
                "Metrics, costs, risks, disciplines, and provenance references are caller-supplied judgments and are not independently verified.",
                "Exact normalized question matching detects only literal near-identical wording; it does not establish semantic novelty or eliminate conceptual duplication.",
                "The weighted risk-adjusted utility per cost is a prioritization heuristic, not a scientific truth score or globally optimal allocation.",
                "Cross-disciplinary co-tagging does not establish a shared mechanism or causal relationship.",
                "All directions require literature review, expert assessment, protocol design, and explicit authorization before execution."]}
        _canonical(report)
        row=self.db.execute("SELECT record_hash FROM research_opportunity_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous=row[0] if row else self.GENESIS
        record_hash=_digest({"report":report,"previous_hash":previous})
        with self.db:
            self.db.execute("INSERT INTO research_opportunity_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                (report["report_id"],_canonical(report),previous,record_hash,created))
        return {**report,"previous_hash":previous,"record_hash":record_hash}

    def verify_ledger(self):
        previous, checked = self.GENESIS, 0
        for raw, prev, stored in self.db.execute("SELECT report_json,previous_hash,record_hash FROM research_opportunity_reports ORDER BY seq"):
            if prev != previous or _digest({"report":json.loads(raw),"previous_hash":prev}) != stored:
                return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous, checked = stored, checked+1
        return {"valid":True,"records_checked":checked,"head_hash":previous}

    def close(self):
        self.db.close()
