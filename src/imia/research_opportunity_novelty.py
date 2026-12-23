"""Auditable literature-based screening of proposed research opportunities.

This module consumes structured literature records supplied by an upstream
retrieval/review process. It does not itself search the web, authenticate
publications, or determine scientific truth.
"""
import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone


class NoveltyAssessmentError(ValueError):
    """Invalid novelty-assessment input."""


GENESIS = "0" * 64
STATUSES = {
    "POTENTIALLY_NOVEL_NEEDS_REVIEW",
    "SUBSTANTIALLY_OVERLAPPING",
    "CONTRADICTED_OR_CONTESTED",
    "INSUFFICIENT_LITERATURE_COVERAGE",
    "ESTABLISHED_TOPIC_WITH_UNRESOLVED_GAP",
}


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise NoveltyAssessmentError("records must be finite JSON-compatible values")


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise NoveltyAssessmentError(field + " must be non-empty text")
    return value.strip()


def _string_list(value, field, minimum=0):
    if not isinstance(value, list) or any(not isinstance(v, str) or not v.strip() for v in value):
        raise NoveltyAssessmentError(field + " must be a list of non-empty strings")
    result = sorted(set(v.strip() for v in value))
    if len(result) < minimum:
        raise NoveltyAssessmentError(field + " must contain at least " + str(minimum) + " item(s)")
    return result


def _norm(value):
    return " ".join(re.findall(r"[a-z0-9]+", value.lower()))


def _overlap(left, right):
    return len(set(left) & set(right))


class ResearchOpportunityNoveltyAssessor:
    GENESIS = GENESIS

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS novelty_assessment_reports(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS novelty_reports_no_update
        BEFORE UPDATE ON novelty_assessment_reports BEGIN SELECT RAISE(ABORT,'append-only novelty ledger'); END;
        CREATE TRIGGER IF NOT EXISTS novelty_reports_no_delete
        BEFORE DELETE ON novelty_assessment_reports BEGIN SELECT RAISE(ABORT,'append-only novelty ledger'); END;
        """)
        self.db.commit()

    @staticmethod
    def _validate_direction(item):
        if not isinstance(item, dict):
            raise NoveltyAssessmentError("each direction must be an object")
        direction_id = _required_text(item.get("candidate_id") or item.get("direction_id"), "direction_id")
        question = _required_text(item.get("research_question"), "research_question")
        disciplines = _string_list(item.get("disciplines"), "disciplines", 1)
        source_refs = _string_list(item.get("source_refs"), "direction.source_refs", 1)
        return {"direction_id": direction_id, "research_question": question,
                "normalized_question": _norm(question), "disciplines": disciplines,
                "source_refs": source_refs,
                "concept_tags": _string_list(item.get("concept_tags", []), "direction.concept_tags"),
                "proposition_keys": _string_list(item.get("proposition_keys", []), "direction.proposition_keys")}

    @staticmethod
    def _validate_literature(records):
        if not isinstance(records, list):
            raise NoveltyAssessmentError("literature_records must be a list")
        clean, seen = [], set()
        for item in records:
            if not isinstance(item, dict):
                raise NoveltyAssessmentError("each literature record must be an object")
            sid = _required_text(item.get("source_id"), "literature.source_id")
            if sid in seen:
                raise NoveltyAssessmentError("duplicate literature source_id: " + sid)
            seen.add(sid)
            title = _required_text(item.get("title"), "literature.title")
            year = item.get("publication_year")
            if isinstance(year, bool) or not isinstance(year, int) or not 1000 <= year <= 3000:
                raise NoveltyAssessmentError("publication_year must be a plausible integer year")
            abstract = _required_text(item.get("abstract") or item.get("summary"), "literature.abstract")
            disciplines = _string_list(item.get("disciplines"), "literature.disciplines", 1)
            concepts = _string_list(item.get("concept_tags"), "literature.concept_tags")
            propositions = _string_list(item.get("proposition_keys"), "literature.proposition_keys")
            evidence_refs = _string_list(item.get("evidence_refs"), "literature.evidence_refs", 1)
            locator = item.get("doi") or item.get("url")
            locator = _required_text(locator, "literature.doi_or_url")
            polarity = item.get("polarity", "UNSPECIFIED")
            if polarity not in ("SUPPORTS", "CONTRADICTS", "MIXED", "UNSPECIFIED"):
                raise NoveltyAssessmentError("polarity must be SUPPORTS, CONTRADICTS, MIXED, or UNSPECIFIED")
            clean.append({"source_id":sid,"title":title,"publication_year":year,
                "abstract":abstract,"disciplines":disciplines,"concept_tags":concepts,
                "proposition_keys":propositions,"evidence_refs":evidence_refs,
                "locator":locator,"polarity":polarity,
                "normalized_title":_norm(title)})
        return clean

    def assess(self, *, assessment_id, directions, literature_records,
               minimum_sources=3, minimum_discipline_coverage=1, now=None):
        assessment_id = _required_text(assessment_id, "assessment_id")
        if not isinstance(directions, list) or not directions:
            raise NoveltyAssessmentError("directions must be a non-empty list")
        if isinstance(minimum_sources, bool) or not isinstance(minimum_sources, int) or minimum_sources < 1:
            raise NoveltyAssessmentError("minimum_sources must be a positive integer")
        if isinstance(minimum_discipline_coverage, bool) or not isinstance(minimum_discipline_coverage, int) or minimum_discipline_coverage < 1:
            raise NoveltyAssessmentError("minimum_discipline_coverage must be a positive integer")
        clean_directions = [self._validate_direction(d) for d in directions]
        if len({d["direction_id"] for d in clean_directions}) != len(clean_directions):
            raise NoveltyAssessmentError("direction identifiers must be unique")
        literature = self._validate_literature(literature_records)
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise NoveltyAssessmentError("now must be timezone-aware")
        created = timestamp.astimezone(timezone.utc).isoformat()
        dossiers = []
        for direction in clean_directions:
            related = []
            for work in literature:
                concept_matches = sorted(set(direction["disciplines"]) & set(work["disciplines"]))
                # Discipline overlap is reported as context, not treated as novelty evidence.
                title_exact = direction["normalized_question"] == work["normalized_title"]
                proposition_matches = sorted(set(direction.get("proposition_keys", [])) & set(work["proposition_keys"]))
                concept_matches_tags = sorted(set(direction.get("concept_tags", [])) & set(work["concept_tags"]))
                # Candidate records may optionally carry explicit concept/proposition keys.
                if title_exact or proposition_matches or concept_matches_tags:
                    related.append({"source_id":work["source_id"],"title":work["title"],
                        "publication_year":work["publication_year"],"locator":work["locator"],
                        "evidence_refs":work["evidence_refs"],"polarity":work["polarity"],
                        "match_types":(["EXACT_NORMALIZED_TITLE"] if title_exact else []) +
                            (["SHARED_PROPOSITION_KEY"] if proposition_matches else []) +
                            (["SHARED_CONCEPT_TAG"] if concept_matches_tags else []),
                        "matched_proposition_keys":proposition_matches,
                        "matched_concept_tags":concept_matches_tags,
                        "discipline_context":concept_matches})
            covered = sorted({d for work in literature for d in work["disciplines"] if d in direction["disciplines"]})
            contradictions = [w for w in related if w["polarity"] in ("CONTRADICTS", "MIXED")]
            exact_or_proposition = [w for w in related if "EXACT_NORMALIZED_TITLE" in w["match_types"] or "SHARED_PROPOSITION_KEY" in w["match_types"]]
            source_count = len(literature)
            enough = source_count >= minimum_sources and len(covered) >= minimum_discipline_coverage
            if not enough:
                status = "INSUFFICIENT_LITERATURE_COVERAGE"
            elif contradictions:
                status = "CONTRADICTED_OR_CONTESTED"
            elif exact_or_proposition:
                status = "SUBSTANTIALLY_OVERLAPPING"
            elif related:
                status = "ESTABLISHED_TOPIC_WITH_UNRESOLVED_GAP"
            else:
                status = "POTENTIALLY_NOVEL_NEEDS_REVIEW"
            # A bounded screening signal, not a probability or novelty truth score.
            coverage = min(1.0, source_count / max(minimum_sources, 1))
            discipline_coverage = min(1.0, len(covered) / max(len(direction["disciplines"]), 1))
            signal = None if not enough else round(max(0.0, 1.0 - min(1.0,
                0.55 * (len(exact_or_proposition) > 0) +
                0.25 * (len(related) > 0) +
                0.20 * min(1.0, len(related) / max(source_count, 1)))), 4)
            dossiers.append({"direction_id":direction["direction_id"],
                "research_question":direction["research_question"],"disciplines":direction["disciplines"],
                "candidate_source_refs":direction["source_refs"],"status":status,
                "literature_coverage":{"records_reviewed":source_count,
                    "minimum_sources_required":minimum_sources,"candidate_disciplines_covered":covered,
                    "minimum_discipline_coverage_required":minimum_discipline_coverage,
                    "coverage_sufficient":enough,"source_independence_verified":False},
                "novelty_signal":signal,"novelty_signal_interpretation":
                    "Heuristic screening indicator only; not a probability, proof of originality, or publication-level novelty determination.",
                "related_literature":related,"contradiction_or_mixed_records":contradictions,
                "unresolved_questions_for_reviewer":[
                    "Are the supplied records comprehensive for the relevant databases, languages, dates, and grey literature?",
                    "Are the sources independent and the cited evidence accessible and correctly represented?",
                    "Do the shared concepts or propositions have equivalent operational definitions and scope?",
                    "What precise contribution remains after expert review of the closest prior work?"],
                "recommended_review_action":("EXPAND_LITERATURE_SEARCH" if status=="INSUFFICIENT_LITERATURE_COVERAGE"
                    else "RECONCILE_CONFLICTING_EVIDENCE" if status=="CONTRADICTED_OR_CONTESTED"
                    else "COMPARE_METHODS_SCOPE_AND_CONTRIBUTION" if status in ("SUBSTANTIALLY_OVERLAPPING","ESTABLISHED_TOPIC_WITH_UNRESOLVED_GAP")
                    else "INDEPENDENT_EXPERT_NOVELTY_REVIEW"),
                "execution_status":"PROPOSED_NOT_AUTHORIZED"})
        report = {"schema":"imia.research-opportunity-novelty-assessment/1.0",
            "report_id":str(uuid.uuid4()),"assessment_id":assessment_id,"created_at":created,
            "input_counts":{"directions":len(dossiers),"literature_records":len(literature)},
            "literature_record_digests":{w["source_id"]:_digest(w) for w in literature},
            "dossiers":dossiers,"governance":{"decision":"HUMAN_REVIEW_REQUIRED",
                "literature_search_performed_by_this_module":False,"source_authenticity_verified":False,
                "novelty_established":False,"hypotheses_accepted":False,"experiments_executed":False,
                "resources_committed":False,"claim_or_evidence_state_changed":False},
            "epistemic_limits":[
                "The module assesses only literature records supplied by the caller; it does not retrieve or search literature.",
                "Source identifiers, DOI/URLs, abstracts, evidence references, tags, proposition keys, and polarity are not independently authenticated.",
                "Concept and proposition matching is exact after trimming and case-sensitive tag semantics; no embeddings, ontology reasoning, or semantic entailment are implemented.",
                "A lack of matches is not evidence that no prior work exists; incomplete coverage must not be interpreted as novelty.",
                "Discipline overlap is contextual only and does not imply conceptual overlap, mechanism, or causality.",
                "Contradiction flags reflect caller-declared polarity and matched keys; they do not adjudicate the underlying evidence.",
                "The novelty_signal is a bounded heuristic for triage, not a calibrated probability, scientific truth score, or proof of originality.",
                "All dossiers require comprehensive search, expert review, and explicit governance authorization before research execution."]}
        previous_row = self.db.execute("SELECT record_hash FROM novelty_assessment_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous = previous_row[0] if previous_row else GENESIS
        record_hash = _digest({"report":report,"previous_hash":previous})
        with self.db:
            self.db.execute("INSERT INTO novelty_assessment_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                (report["report_id"],_canonical(report),previous,record_hash,created))
        return {**report,"previous_hash":previous,"record_hash":record_hash}

    def verify_ledger(self):
        previous, checked = GENESIS, 0
        for raw, prev, stored in self.db.execute("SELECT report_json,previous_hash,record_hash FROM novelty_assessment_reports ORDER BY seq"):
            if prev != previous or _digest({"report":json.loads(raw),"previous_hash":prev}) != stored:
                return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous, checked = stored, checked+1
        return {"valid":True,"records_checked":checked,"head_hash":previous}

    def close(self):
        self.db.close()
