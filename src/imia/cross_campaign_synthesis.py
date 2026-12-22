"""Cross-campaign knowledge synthesis with explicit provenance and epistemic limits.

Consumes structured claim observations from campaign outputs. Agreement is not
independence; contradictions are not adjudications; suggestions are not accepted
hypotheses. No scientific claim state is changed.
"""
import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone


class SynthesisError(ValueError):
    """Invalid cross-campaign synthesis input."""


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise SynthesisError("inputs must be finite JSON-compatible values")


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


class CrossCampaignKnowledgeSynthesizer:
    GENESIS = "0" * 64

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS cross_campaign_reports(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS cross_campaign_no_update
        BEFORE UPDATE ON cross_campaign_reports BEGIN SELECT RAISE(ABORT,'append-only synthesis ledger'); END;
        CREATE TRIGGER IF NOT EXISTS cross_campaign_no_delete
        BEFORE DELETE ON cross_campaign_reports BEGIN SELECT RAISE(ABORT,'append-only synthesis ledger'); END;
        """)
        self.db.commit()

    @staticmethod
    def _text(value, field):
        if not isinstance(value, str) or not value.strip():
            raise SynthesisError(field + " must be non-empty text")
        return value.strip()

    @classmethod
    def _normalize(cls, claim):
        if not isinstance(claim, dict):
            raise SynthesisError("each observation must be an object")
        item = dict(claim)
        for field in ("claim_id", "campaign_id", "proposition_key", "polarity", "discipline", "independence_key"):
            item[field] = cls._text(item.get(field), field)
        if item["polarity"] not in {"AFFIRMS", "NEGATES"}:
            raise SynthesisError("polarity must be AFFIRMS or NEGATES")
        item.setdefault("value", None)
        item.setdefault("scope", "unspecified")
        item.setdefault("evidence_refs", [])
        item.setdefault("concept_tags", [])
        item.setdefault("observation_type", "UNSPECIFIED")
        if not isinstance(item["scope"], str) or not item["scope"].strip():
            raise SynthesisError("scope must be non-empty text")
        for field in ("evidence_refs", "concept_tags"):
            if not isinstance(item[field], list) or any(not isinstance(x, str) or not x.strip() for x in item[field]):
                raise SynthesisError(field + " must be a list of non-empty strings")
            item[field] = sorted(set(x.strip() for x in item[field]))
        item["scope"] = item["scope"].strip()
        _canonical(item)
        return item

    @staticmethod
    def _overlap(a, b):
        return a == b or "unspecified" in (a, b)

    def synthesize(self, *, synthesis_id, observations, unresolved_gaps=None,
                   minimum_independent_sources=2, now=None):
        synthesis_id = self._text(synthesis_id, "synthesis_id")
        if isinstance(minimum_independent_sources, bool) or not isinstance(minimum_independent_sources, int) or minimum_independent_sources < 2:
            raise SynthesisError("minimum_independent_sources must be an integer of at least 2")
        if not isinstance(observations, list) or len(observations) < 1:
            raise SynthesisError("observations must be a non-empty list")
        normalized = [self._normalize(x) for x in observations]
        ids = [x["claim_id"] for x in normalized]
        if len(ids) != len(set(ids)):
            raise SynthesisError("claim_id values must be unique")
        gaps = unresolved_gaps or []
        if not isinstance(gaps, list):
            raise SynthesisError("unresolved_gaps must be a list")
        clean_gaps = []
        for gap in gaps:
            if not isinstance(gap, dict):
                raise SynthesisError("each unresolved gap must be an object")
            gap_id = self._text(gap.get("gap_id"), "gap_id")
            tags = gap.get("concept_tags", [])
            if not isinstance(tags, list) or any(not isinstance(x, str) or not x.strip() for x in tags):
                raise SynthesisError("gap concept_tags must be strings")
            clean_gaps.append({"gap_id":gap_id,"description":self._text(gap.get("description"),"gap description"),
                               "concept_tags":sorted(set(x.strip() for x in tags)),
                               "source_refs":gap.get("source_refs",[])})
            _canonical(clean_gaps[-1])

        groups = {}
        for item in normalized:
            groups.setdefault((item["proposition_key"], item["scope"]), []).append(item)
        syntheses, replication = [], []
        for (key, scope), items in sorted(groups.items()):
            campaigns = sorted({x["campaign_id"] for x in items})
            independent = sorted({x["independence_key"] for x in items})
            disciplines = sorted({x["discipline"] for x in items})
            polarities = {x["polarity"] for x in items}
            values = { _canonical(x["value"]) for x in items }
            conflict = len(polarities) > 1
            same_result = len(polarities) == 1 and len(values) == 1
            if conflict:
                status = "CONTRADICTORY_OBSERVATIONS"
            elif same_result and len(independent) >= minimum_independent_sources:
                status = "CROSS_SOURCE_AGREEMENT"
            elif same_result:
                status = "AGREEMENT_INSUFFICIENT_INDEPENDENCE"
            else:
                status = "MIXED_OR_UNRESOLVED"
            item = {"proposition_key":key,"scope":scope,"status":status,
                    "observation_count":len(items),"campaign_ids":campaigns,
                    "independence_keys":independent,"independent_source_count":len(independent),
                    "disciplines":disciplines,
                    "evidence_provenance":[{"claim_id":x["claim_id"],"campaign_id":x["campaign_id"],
                        "discipline":x["discipline"],"independence_key":x["independence_key"],
                        "evidence_refs":x["evidence_refs"],"observation_type":x["observation_type"]}
                        for x in sorted(items,key=lambda y:y["claim_id"])],
                    "truth_adjudicated":False}
            syntheses.append(item)
            if status in {"CONTRADICTORY_OBSERVATIONS","AGREEMENT_INSUFFICIENT_INDEPENDENCE","MIXED_OR_UNRESOLVED"}:
                replication.append({"proposition_key":key,"scope":scope,
                    "reason":"CONTRADICTION_REQUIRES_DISCRIMINATING_STUDY" if conflict else
                             "INSUFFICIENT_INDEPENDENT_SOURCES" if len(independent)<minimum_independent_sources else
                             "HETEROGENEOUS_OBSERVATIONS",
                    "independent_source_count":len(independent),"campaign_ids":campaigns,
                    "recommended_action":"DESIGN_INDEPENDENT_REPLICATION_OR_RECONCILIATION",
                    "execution_authorized":False})

        tag_to_claims = {}
        for item in normalized:
            for tag in item["concept_tags"]:
                tag_to_claims.setdefault(tag, []).append(item)
        connections = []
        for tag, items in sorted(tag_to_claims.items()):
            disciplines = sorted({x["discipline"] for x in items})
            campaigns = sorted({x["campaign_id"] for x in items})
            if len(disciplines) > 1:
                connections.append({"concept_tag":tag,"disciplines":disciplines,
                    "campaign_ids":campaigns,"claim_ids":sorted(x["claim_id"] for x in items),
                    "connection_type":"CROSS_DISCIPLINARY_SHARED_TAG",
                    "hypothesis_prompt":"Test whether the shared declared concept links these propositions under a common operational definition.",
                    "hypothesis_accepted":False})
        gap_matches = []
        for gap in clean_gaps:
            matched = sorted(set(gap["concept_tags"]) & set(tag_to_claims))
            if matched:
                gap_matches.append({"gap_id":gap["gap_id"],"description":gap["description"],
                    "matched_concept_tags":matched,"related_claim_ids":sorted({x["claim_id"] for t in matched for x in tag_to_claims[t]}),
                    "portfolio_feedback":"CANDIDATE_RESEARCH_GAP_FOR_HUMAN_REVIEW",
                    "portfolio_updated":False})
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise SynthesisError("now must be timezone-aware")
        report = {"schema":"imia.cross-campaign-knowledge-synthesis/1.0",
            "report_id":str(uuid.uuid4()),"synthesis_id":synthesis_id,
            "created_at":timestamp.astimezone(timezone.utc).isoformat(),
            "campaign_count":len({x["campaign_id"] for x in normalized}),
            "observation_count":len(normalized),"proposition_group_count":len(syntheses),
            "proposition_syntheses":syntheses,"replication_recommendations":replication,
            "cross_disciplinary_connections":connections,"unresolved_gap_feedback":gap_matches,
            "summary":{"agreement":sum(x["status"]=="CROSS_SOURCE_AGREEMENT" for x in syntheses),
                "contradictions":sum(x["status"]=="CONTRADICTORY_OBSERVATIONS" for x in syntheses),
                "insufficient_independence":sum(x["status"]=="AGREEMENT_INSUFFICIENT_INDEPENDENCE" for x in syntheses),
                "replication_flags":len(replication),"cross_disciplinary_connections":len(connections),
                "matched_gaps":len(gap_matches)},
            "controls":{"hypotheses_generated_as_prompts_only":True,"claim_state_changed":False,
                "evidence_registry_changed":False,"portfolio_updated":False,
                "scientific_truth_adjudicated":False},
            "epistemic_limits":[
                "Proposition keys, scope, discipline, concept tags, and independence keys are caller-declared structured metadata.",
                "Distinct campaign IDs do not establish independent cohorts; independence is grouped only by caller-supplied independence_key.",
                "Agreement and contradiction are descriptive comparisons, not statistical inference or scientific adjudication.",
                "Values are compared as exact JSON representations; units, ontology, and semantic equivalence are not normalized.",
                "Cross-disciplinary links and hypothesis prompts are candidates requiring expert review and discriminating tests.",
                "Unresolved gap feedback is advisory and does not modify the research portfolio.",
                "Evidence references preserve provenance pointers but do not authenticate source contents.",
                "No evidence status, hypothesis status, or scientific claim state is promoted or changed."
            ]}
        _canonical(report)
        row = self.db.execute("SELECT record_hash FROM cross_campaign_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous = row[0] if row else self.GENESIS
        record_hash = _digest({"report":report,"previous_hash":previous})
        with self.db:
            self.db.execute("INSERT INTO cross_campaign_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                (report["report_id"],_canonical(report),previous,record_hash,report["created_at"]))
        return {**report,"previous_hash":previous,"record_hash":record_hash}

    def verify_ledger(self):
        previous, checked = self.GENESIS, 0
        for raw, prev, stored in self.db.execute("SELECT report_json,previous_hash,record_hash FROM cross_campaign_reports ORDER BY seq"):
            if prev != previous or _digest({"report":json.loads(raw),"previous_hash":prev}) != stored:
                return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous, checked = stored, checked+1
        return {"valid":True,"records_checked":checked,"head_hash":previous}

    def close(self):
        self.db.close()
