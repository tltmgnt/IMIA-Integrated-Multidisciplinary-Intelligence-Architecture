"""Crossref literature retrieval with explicit provenance and coverage accounting.

Network access is isolated behind an injectable transport for deterministic
testing. Retrieved metadata is not independently authenticated or peer reviewed.
"""
import hashlib
import html
import json
import re
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class LiteratureRetrievalError(ValueError):
    """Invalid retrieval request or provider response."""


GENESIS = "0" * 64
CROSSREF_ENDPOINT = "https://api.crossref.org/works"


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise LiteratureRetrievalError("values must be finite JSON-compatible data")


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise LiteratureRetrievalError(field + " must be non-empty text")
    return value.strip()


def _clean_abstract(value):
    if not isinstance(value, str):
        return ""
    value = re.sub(r"<[^>]*>", " ", value)
    return re.sub(r"\\s+", " ", html.unescape(value)).strip()


def _normalized_title(value):
    return " ".join(re.findall(r"[a-z0-9]+", value.lower()))


def _year(item):
    for key in ("published-print", "published-online", "published", "created", "issued"):
        date = item.get(key)
        if isinstance(date, dict):
            parts = date.get("date-parts") or []
            if parts and parts[0] and isinstance(parts[0][0], int):
                return parts[0][0]
    return None


def _default_transport(url, timeout):
    request = Request(url, headers={"User-Agent":"IMIA-Literature-Retrieval/1.0 (mailto:research@example.org)"})
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


class CrossrefLiteratureRetriever:
    """Retrieve Crossref works and preserve query-level and record-level provenance."""

    GENESIS = GENESIS

    def __init__(self, path=":memory:", transport=None, timeout=20, pause_seconds=0.0):
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
            raise LiteratureRetrievalError("timeout must be positive")
        if isinstance(pause_seconds, bool) or not isinstance(pause_seconds, (int, float)) or pause_seconds < 0:
            raise LiteratureRetrievalError("pause_seconds must be non-negative")
        self.db = sqlite3.connect(path)
        self.transport = transport or _default_transport
        self.timeout = float(timeout)
        self.pause_seconds = float(pause_seconds)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS literature_retrieval_reports(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS literature_reports_no_update
        BEFORE UPDATE ON literature_retrieval_reports BEGIN SELECT RAISE(ABORT,'append-only retrieval ledger'); END;
        CREATE TRIGGER IF NOT EXISTS literature_reports_no_delete
        BEFORE DELETE ON literature_retrieval_reports BEGIN SELECT RAISE(ABORT,'append-only retrieval ledger'); END;
        """)
        self.db.commit()

    def _request_page(self, query, rows, cursor, mailto):
        params = {"query.bibliographic":query,"rows":rows,"cursor":cursor}
        if mailto:
            params["mailto"] = mailto
        url = CROSSREF_ENDPOINT + "?" + urlencode(params)
        payload = self.transport(url, self.timeout)
        if not isinstance(payload, dict):
            raise LiteratureRetrievalError("provider transport must return a JSON object")
        message = payload.get("message")
        if not isinstance(message, dict) or not isinstance(message.get("items"), list):
            raise LiteratureRetrievalError("Crossref response is missing message.items")
        return url, message

    def search(self, *, retrieval_id, queries, rows_per_page=20, max_pages=2,
               mailto=None, now=None):
        retrieval_id = _text(retrieval_id, "retrieval_id")
        if not isinstance(queries, list) or not queries or any(not isinstance(q, str) or not q.strip() for q in queries):
            raise LiteratureRetrievalError("queries must be a non-empty list of non-empty strings")
        queries = list(dict.fromkeys(q.strip() for q in queries))
        if isinstance(rows_per_page, bool) or not isinstance(rows_per_page, int) or not 1 <= rows_per_page <= 100:
            raise LiteratureRetrievalError("rows_per_page must be an integer from 1 to 100")
        if isinstance(max_pages, bool) or not isinstance(max_pages, int) or not 1 <= max_pages <= 20:
            raise LiteratureRetrievalError("max_pages must be an integer from 1 to 20")
        if mailto is not None:
            mailto = _text(mailto, "mailto")
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise LiteratureRetrievalError("now must be timezone-aware")
        retrieved_at = timestamp.astimezone(timezone.utc).isoformat()
        collected, query_reports = [], []
        for query in queries:
            cursor, pages, total_results = "*", 0, None
            errors, page_digests, seen_cursors = [], [], set()
            for page_index in range(max_pages):
                if cursor in seen_cursors:
                    errors.append("PROVIDER_CURSOR_REPEATED")
                    break
                seen_cursors.add(cursor)
                try:
                    endpoint, message = self._request_page(query, rows_per_page, cursor, mailto)
                    if total_results is None:
                        total_results = message.get("total-results")
                    items = message["items"]
                    page_digests.append(_digest(items))
                    for position, raw in enumerate(items):
                        if not isinstance(raw, dict):
                            errors.append("MALFORMED_ITEM_PAGE_" + str(page_index))
                            continue
                        title_values = raw.get("title") or []
                        title = title_values[0].strip() if title_values and isinstance(title_values[0], str) else ""
                        doi = (raw.get("DOI") or "").strip().lower()
                        url = (raw.get("URL") or "").strip()
                        work_id = doi or raw.get("id") or url
                        year = _year(raw)
                        abstract = _clean_abstract(raw.get("abstract"))
                        if not title or not work_id or not year or not url:
                            errors.append("INCOMPLETE_METADATA_PAGE_" + str(page_index) + "_ITEM_" + str(position))
                            continue
                        subjects = raw.get("subject") or []
                        if not isinstance(subjects, list):
                            subjects = []
                        subjects = sorted(set(s.strip() for s in subjects if isinstance(s, str) and s.strip()))
                        authors = []
                        for author in raw.get("author") or []:
                            if isinstance(author, dict):
                                name = " ".join(x for x in (author.get("given"), author.get("family")) if isinstance(x, str) and x)
                                if name:
                                    authors.append(name)
                        source_id = "doi:" + doi if doi else "crossref:" + str(work_id)
                        evidence_refs = [source_id, url]
                        record = {
                            "source_id":source_id,"title":title,"publication_year":year,
                            "abstract":abstract,"summary":abstract,
                            "disciplines":subjects or ["unspecified"],"concept_tags":subjects,
                            "proposition_keys":[],"evidence_refs":evidence_refs,
                            "doi":doi or None,"url":url,"locator":doi or url,
                            "provider":"crossref","retrieval_query":query,
                            "retrieved_at":retrieved_at,"retrieval_endpoint":endpoint,
                            "page_index":page_index,"item_position":position,
                            "publication_type":raw.get("type"),
                            "published_date":raw.get("published-print") or raw.get("published-online") or raw.get("published"),
                            "authors":authors,"raw_item_digest":_digest(raw),
                            "abstract_available":bool(abstract),
                            "novelty_assessment_eligible":bool(abstract),
                            "source_authenticity_verified":False
                        }
                        record["record_digest"] = _digest(record)
                        collected.append(record)
                    pages += 1
                    next_cursor = message.get("next-cursor")
                    if not items or not next_cursor or len(items) < rows_per_page:
                        break
                    cursor = next_cursor
                    if self.pause_seconds:
                        time.sleep(self.pause_seconds)
                except Exception as exc:
                    errors.append(type(exc).__name__ + ": " + str(exc)[:300])
                    break
            query_reports.append({"query":query,"provider":"crossref",
                "endpoint":CROSSREF_ENDPOINT,"pages_retrieved":pages,
                "records_reported_by_provider":total_results,
                "records_received":sum(1 for r in collected if r["retrieval_query"] == query),
                "page_response_digests":page_digests,"errors":errors,
                "status":"FAILED" if pages == 0 else "PARTIAL" if errors or
                    (total_results is not None and pages == max_pages and
                     sum(1 for r in collected if r["retrieval_query"] == query) < total_results)
                    else "COMPLETED",
                "pagination_cap_reached":pages == max_pages})
        # DOI-first deduplication; fallback to normalized title + publication year.
        merged = {}
        for record in collected:
            key = record["doi"] and ("doi", record["doi"]) or (
                "title_year", _normalized_title(record["title"]), record["publication_year"])
            if key not in merged:
                merged[key] = record
            else:
                prior = merged[key]
                prior["retrieval_queries"] = sorted(set(prior.get("retrieval_queries", [prior["retrieval_query"]]) + [record["retrieval_query"]]))
                prior["duplicate_source_ids"] = sorted(set(prior.get("duplicate_source_ids", []) + [record["source_id"]]))
                prior["evidence_refs"] = sorted(set(prior["evidence_refs"] + record["evidence_refs"]))
                prior["record_digest"] = _digest({k:v for k,v in prior.items() if k != "record_digest"})
        records = list(merged.values())
        novelty_records = []
        for record in records:
            if record["novelty_assessment_eligible"]:
                novelty_records.append({"source_id":record["source_id"],"title":record["title"],
                    "publication_year":record["publication_year"],"abstract":record["abstract"],
                    "disciplines":record["disciplines"],"concept_tags":record["concept_tags"],
                    "proposition_keys":[],"evidence_refs":record["evidence_refs"],
                    "doi":record["doi"],"url":record["url"],"polarity":"UNSPECIFIED"})
        report = {"schema":"imia.crossref-literature-retrieval/1.0",
            "report_id":str(uuid.uuid4()),"retrieval_id":retrieval_id,"retrieved_at":retrieved_at,
            "provider":"crossref","queries":query_reports,"records_retrieved":len(collected),
            "unique_records":len(records),"duplicate_records_removed":len(collected)-len(records),
            "records_with_abstract":sum(1 for r in records if r["abstract_available"]),
            "records_missing_abstract":sum(1 for r in records if not r["abstract_available"]),
            "novelty_assessment_eligible_records":len(novelty_records),
            "records":records,"novelty_assessment_records":novelty_records,
            "coverage":{"all_queries_completed":all(q["status"]=="COMPLETED" for q in query_reports),
                "failed_queries":[q["query"] for q in query_reports if q["status"]=="FAILED"],
                "partial_queries":[q["query"] for q in query_reports if q["status"]=="PARTIAL"],
                "provider_total_results_reported":[q["records_reported_by_provider"] for q in query_reports]},
            "governance":{"live_provider_contacted":True,"provider":"Crossref",
                "source_authenticity_verified":False,"peer_review_quality_assessed":False,
                "literature_search_comprehensive":False,"novelty_established":False,
                "claim_or_evidence_state_changed":False},
            "epistemic_limits":[
                "Crossref metadata retrieval does not establish source authenticity, peer-review quality, methodological validity, or scientific truth.",
                "Coverage is bounded by the submitted queries, Crossref index, pagination cap, provider response, and available metadata.",
                "Records without abstracts are retained for audit but excluded from the Milestone 31 novelty-assessment adapter output.",
                "Discipline labels are Crossref subject metadata and may be missing, broad, or inconsistent.",
                "DOI-first and normalized-title/year deduplication can merge records that require human disambiguation or fail to merge variants.",
                "This provider adapter does not search other scholarly indexes, full text, preprints, patents, books, or grey literature unless separately integrated."]}
        previous_row = self.db.execute("SELECT record_hash FROM literature_retrieval_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous = previous_row[0] if previous_row else GENESIS
        record_hash = _digest({"report":report,"previous_hash":previous})
        with self.db:
            self.db.execute("INSERT INTO literature_retrieval_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                (report["report_id"],_canonical(report),previous,record_hash,retrieved_at))
        return {**report,"previous_hash":previous,"record_hash":record_hash}

    def verify_ledger(self):
        previous, checked = GENESIS, 0
        for raw, prev, stored in self.db.execute("SELECT report_json,previous_hash,record_hash FROM literature_retrieval_reports ORDER BY seq"):
            if prev != previous or _digest({"report":json.loads(raw),"previous_hash":prev}) != stored:
                return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous, checked = stored, checked + 1
        return {"valid":True,"records_checked":checked,"head_hash":previous}

    def close(self):
        self.db.close()
