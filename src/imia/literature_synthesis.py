"""Auditable synthesis and evidence mapping over retrieved literature.

Claim annotations are explicit reviewer/upstream inputs. This module does not
extract claims from arbitrary abstracts or full text and does not adjudicate truth.
"""
import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone


class LiteratureSynthesisError(ValueError):
    """Invalid literature-synthesis input."""


GENESIS = "0" * 64
POLARITIES = {"SUPPORTS", "CONTRADICTS", "MIXED", "UNSPECIFIED"}
EVIDENCE_MODES = {"DIRECT", "INFERRED"}


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise LiteratureSynthesisError("values must be finite JSON-compatible data")


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise LiteratureSynthesisError(field + " must be non-empty text")
    return value.strip()


def _strings(value, field, minimum=0):
    if not isinstance(value, list) or any(not isinstance(x, str) or not x.strip() for x in value):
        raise LiteratureSynthesisError(field + " must be a list of non-empty strings")
    result = sorted(set(x.strip() for x in value))
    if len(result) < minimum:
        raise LiteratureSynthesisError(field + " must contain at least " + str(minimum) + " item(s)")
    return result


def _norm(value):
    return " ".join(re.findall(r"[a-z0-9]+", value.casefold()))


class LiteratureSynthesisEngine:
    """Map explicit publication-linked claims to research directions."""

    GENESIS = GENESIS

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS literature_synthesis_reports(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS synthesis_no_update
        BEFORE UPDATE ON literature_synthesis_reports BEGIN SELECT RAISE(ABORT,'append-only synthesis ledger'); END;
        CREATE TRIGGER IF NOT EXISTS synthesis_no_delete
        BEFORE DELETE ON literature_synthesis_reports BEGIN SELECT RAISE(ABORT,'append-only synthesis ledger'); END;
        """)
        self.db.commit()

    @staticmethod
    def _validate_directions(directions):
        if not isinstance(directions, list) or not directions:
            raise LiteratureSynthesisError("directions must be a non-empty list")
        clean, seen = [], set()
        for item in directions:
            if not isinstance(item, dict):
                raise LiteratureSynthesisError("each direction must be an object")
            did = _text(item.get("candidate_id") or item.get("direction_id"), "direction_id")
            if did in seen:
                raise LiteratureSynthesisError("direction identifiers must be unique")
            seen.add(did)
            clean.append({"direction_id":did,
                "research_question":_text(item.get("research_question"), "research_question"),
                "disciplines":_strings(item.get("disciplines", []), "direction.disciplines"),
                "proposition_keys":_strings(item.get("proposition_keys", []), "direction.proposition_keys"),
                "source_refs":_strings(item.get("source_refs", []), "direction.source_refs")})
        return clean

    @staticmethod
    def _validate_retrieval_report(report):
        if not isinstance(report, dict):
            raise LiteratureSynthesisError("retrieval_report must be an object")
        records = report.get("records")
        if not isinstance(records, list):
            raise LiteratureSynthesisError("retrieval_report.records must be a list")
        clean, seen = {}, set()
        for item in records:
            if not isinstance(item, dict):
                raise LiteratureSynthesisError("each retrieved record must be an object")
            sid = _text(item.get("source_id"), "record.source_id")
            if sid in seen:
                raise LiteratureSynthesisError("duplicate retrieved source_id: " + sid)
            seen.add(sid)
            clean[sid] = {"source_id":sid,
                "title":_text(item.get("title"), "record.title"),
                "publication_year":item.get("publication_year"),
                "doi":item.get("doi"), "url":item.get("url"),
                "record_digest":item.get("record_digest"),
                "abstract_available":bool(item.get("abstract_available", bool(item.get("abstract")))),
                "retrieval_query":item.get("retrieval_query")}
        return clean

    @staticmethod
    def _validate_claims(claims, sources, direction_ids):
        if not isinstance(claims, list):
            raise LiteratureSynthesisError("claim_annotations must be a list")
        clean, seen = [], set()
        for item in claims:
            if not isinstance(item, dict):
                raise LiteratureSynthesisError("each claim annotation must be an object")
            claim_id = _text(item.get("claim_id"), "claim_id")
            if claim_id in seen:
                raise LiteratureSynthesisError("duplicate claim_id: " + claim_id)
            seen.add(claim_id)
            sid = _text(item.get("source_id"), "claim.source_id")
            if sid not in sources:
                raise LiteratureSynthesisError("claim references a source absent from retrieval report: " + sid)
            excerpt = _text(item.get("excerpt"), "claim.excerpt")
            proposition = _text(item.get("proposition_key"), "claim.proposition_key")
            polarity = item.get("polarity", "UNSPECIFIED")
            if polarity not in POLARITIES:
                raise LiteratureSynthesisError("invalid claim polarity")
            mode = item.get("evidence_mode", "DIRECT")
            if mode not in EVIDENCE_MODES:
                raise LiteratureSynthesisError("evidence_mode must be DIRECT or INFERRED")
            mapped = _strings(item.get("direction_ids", []), "claim.direction_ids")
            unknown = sorted(set(mapped) - direction_ids)
            if unknown:
                raise LiteratureSynthesisError("claim references unknown direction_ids: " + ", ".join(unknown))
            scope = _text(item.get("scope", "unspecified"), "claim.scope")
            clean.append({"claim_id":claim_id,"source_id":sid,"excerpt":excerpt,
                "proposition_key":proposition,"polarity":polarity,"evidence_mode":mode,
                "direction_ids":mapped,"scope":scope,
                "method":str(item.get("method") or "unspecified").strip() or "unspecified",
                "population":str(item.get("population") or "unspecified").strip() or "unspecified",
                "limitations":_strings(item.get("limitations", []), "claim.limitations"),
                "independence_group":str(item.get("independence_group") or sid).strip() or sid,
                "annotation_note":str(item.get("annotation_note") or "").strip()})
        return clean

    def synthesize(self, *, synthesis_id, directions, retrieval_report,
                   claim_annotations, minimum_independent_groups=2, now=None):
        synthesis_id = _text(synthesis_id, "synthesis_id")
        if isinstance(minimum_independent_groups, bool) or not isinstance(minimum_independent_groups, int) or minimum_independent_groups < 1:
            raise LiteratureSynthesisError("minimum_independent_groups must be a positive integer")
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise LiteratureSynthesisError("now must be timezone-aware")
        created = timestamp.astimezone(timezone.utc).isoformat()
        clean_directions = self._validate_directions(directions)
        sources = self._validate_retrieval_report(retrieval_report)
        direction_ids = {d["direction_id"] for d in clean_directions}
        claims = self._validate_claims(claim_annotations, sources, direction_ids)

        # Group only by explicit proposition key and exact scope. No semantic inference.
        groups = {}
        for claim in claims:
            key = (claim["proposition_key"], _norm(claim["scope"]))
            groups.setdefault(key, []).append(claim)
        comparisons = []
        for (proposition, scope), members in sorted(groups.items()):
            direct = [c for c in members if c["evidence_mode"] == "DIRECT"]
            supporting = [c for c in direct if c["polarity"] == "SUPPORTS"]
            contradicting = [c for c in direct if c["polarity"] == "CONTRADICTS"]
            mixed = [c for c in direct if c["polarity"] == "MIXED"]
            groups_count = len({c["independence_group"] for c in direct})
            if supporting and contradicting:
                status = "CONFLICTING_DIRECT_FINDINGS"
            elif mixed or any(c["polarity"] == "UNSPECIFIED" for c in direct):
                status = "MIXED_OR_UNRESOLVED"
            elif len(supporting) > 0 and groups_count >= minimum_independent_groups:
                status = "CONVERGENT_DIRECT_FINDINGS_REQUIRES_REVIEW"
            elif supporting or contradicting:
                status = "SINGLE_GROUP_OR_INSUFFICIENT_CORROBORATION"
            else:
                status = "NO_DIRECTIONAL_DIRECT_FINDING"
            comparisons.append({"proposition_key":proposition,"normalized_scope":scope,
                "claim_ids":[c["claim_id"] for c in members],
                "direct_claim_ids":[c["claim_id"] for c in direct],
                "inferred_claim_ids":[c["claim_id"] for c in members if c["evidence_mode"]=="INFERRED"],
                "supporting_direct_claim_ids":[c["claim_id"] for c in supporting],
                "contradicting_direct_claim_ids":[c["claim_id"] for c in contradicting],
                "mixed_direct_claim_ids":[c["claim_id"] for c in mixed],
                "declared_independence_groups":groups_count,
                "source_independence_verified":False,"status":status})

        graph_nodes, graph_edges = [], []
        def node(node_id, node_type, **attrs):
            graph_nodes.append({"node_id":node_id,"node_type":node_type,**attrs})
        def edge(source, target, relation, evidence_mode="DIRECT"):
            graph_edges.append({"source":source,"target":target,"relation":relation,
                                "evidence_mode":evidence_mode})
        node("retrieval:" + str(retrieval_report.get("report_id", "unspecified")),
             "RETRIEVAL_REPORT", report_id=retrieval_report.get("report_id"))
        for sid, src in sorted(sources.items()):
            node("source:" + sid, "SOURCE", title=src["title"], locator=src["doi"] or src["url"],
                 record_digest=src["record_digest"])
            edge("retrieval:" + str(retrieval_report.get("report_id", "unspecified")),
                 "source:" + sid, "RETRIEVED")
        for direction in clean_directions:
            did = direction["direction_id"]
            node("direction:" + did, "RESEARCH_DIRECTION",
                 research_question=direction["research_question"])
        for claim in claims:
            cid, sid = claim["claim_id"], claim["source_id"]
            node("claim:" + cid, "ANNOTATED_CLAIM", proposition_key=claim["proposition_key"],
                 polarity=claim["polarity"], scope=claim["scope"],
                 excerpt=claim["excerpt"], evidence_mode=claim["evidence_mode"])
            edge("source:" + sid, "claim:" + cid, "SOURCE_OF", claim["evidence_mode"])
            for did in claim["direction_ids"]:
                edge("claim:" + cid, "direction:" + did, "MAPS_TO_DIRECTION",
                     claim["evidence_mode"])
        for comparison in comparisons:
            pid = "proposition:" + _digest({"key":comparison["proposition_key"],
                                             "scope":comparison["normalized_scope"]})[:20]
            node(pid, "PROPOSITION_SCOPE", proposition_key=comparison["proposition_key"],
                 scope=comparison["normalized_scope"], synthesis_status=comparison["status"])
            for cid in comparison["claim_ids"]:
                edge("claim:" + cid, pid, "ABOUT",
                     "DIRECT" if cid in comparison["direct_claim_ids"] else "INFERRED")

        dossiers = []
        for direction in clean_directions:
            did = direction["direction_id"]
            related = [c for c in claims if did in c["direction_ids"]]
            related_comparisons = [x for x in comparisons if any(
                c["claim_id"] in x["claim_ids"] for c in related)]
            direct = [c for c in related if c["evidence_mode"] == "DIRECT"]
            inferred = [c for c in related if c["evidence_mode"] == "INFERRED"]
            gaps = []
            if not related:
                gaps.append("NO_CLAIMS_MAPPED_TO_DIRECTION")
            if related and not direct:
                gaps.append("NO_DIRECT_FINDINGS_ANNOTATED")
            if any(x["status"] == "CONFLICTING_DIRECT_FINDINGS" for x in related_comparisons):
                gaps.append("CONFLICTING_FINDINGS_REQUIRE_RECONCILIATION")
            if any(x["status"] == "SINGLE_GROUP_OR_INSUFFICIENT_CORROBORATION" for x in related_comparisons):
                gaps.append("INSUFFICIENT_DECLARED_CORROBORATION")
            if any(not c["method"] or c["method"] == "unspecified" for c in related):
                gaps.append("METHOD_DETAILS_MISSING")
            if any(not c["population"] or c["population"] == "unspecified" for c in related):
                gaps.append("POPULATION_OR_SYSTEM_SCOPE_MISSING")
            if any(c["limitations"] for c in related):
                gaps.append("SOURCE_LIMITATIONS_RECORDED_REVIEW_REQUIRED")
            dossiers.append({"direction_id":did,"research_question":direction["research_question"],
                "source_count":len({c["source_id"] for c in related}),
                "direct_claim_count":len(direct),"inferred_claim_count":len(inferred),
                "claim_annotations":[{"claim_id":c["claim_id"],"source_id":c["source_id"],
                    "source_title":sources[c["source_id"]]["title"],
                    "publication_year":sources[c["source_id"]]["publication_year"],
                    "doi":sources[c["source_id"]]["doi"],"url":sources[c["source_id"]]["url"],
                    "excerpt":c["excerpt"],"proposition_key":c["proposition_key"],
                    "polarity":c["polarity"],"evidence_mode":c["evidence_mode"],
                    "scope":c["scope"],"method":c["method"],"population":c["population"],
                    "limitations":c["limitations"]} for c in related],
                "comparisons":related_comparisons,"evidence_gaps":sorted(set(gaps)),
                "competing_explanations_for_review":[
                    "Differences in operational definitions, populations, or study scope may explain divergent findings.",
                    "Differences in measurement, design, analysis, or publication context may explain divergent findings."
                ] if any(x["status"]=="CONFLICTING_DIRECT_FINDINGS" for x in related_comparisons) else [],
                "review_actions":["Verify each excerpt against the cited publication and its context.",
                    "Assess study design, measurement validity, bias, and limitations.",
                    "Independently evaluate source dependence and whether findings are comparable.",
                    "Resolve proposition definitions and scope before drawing a synthesis conclusion."]})
        report = {"schema":"imia.literature-synthesis-evidence-mapping/1.0",
            "report_id":str(uuid.uuid4()),"synthesis_id":synthesis_id,"created_at":created,
            "retrieval_report_id":retrieval_report.get("report_id"),
            "input_counts":{"sources":len(sources),"claim_annotations":len(claims),
                "directions":len(clean_directions),"comparison_groups":len(comparisons)},
            "source_record_digests":{sid:src["record_digest"] for sid,src in sorted(sources.items())},
            "comparisons":comparisons,"direction_dossiers":dossiers,
            "knowledge_graph":{"nodes":graph_nodes,"edges":graph_edges,
                "inferred_edges_are_not_counted_as_direct_evidence":True},
            "governance":{"claim_extraction_automated":False,"annotations_require_source_review":True,
                "source_authenticity_verified":False,"source_independence_verified":False,
                "scientific_truth_adjudicated":False,"hypotheses_accepted":False,
                "experiments_executed":False,"resources_committed":False,
                "claim_or_evidence_state_changed":False,"human_review_required":True},
            "epistemic_limits":[
                "The engine consumes explicit claim annotations; it does not extract claims from arbitrary abstracts or full text.",
                "A source annotation must be checked against the publication; the excerpt is caller supplied and not authenticated.",
                "Comparisons use exact proposition keys and normalized exact scope only; they do not perform semantic entailment, unit conversion, or causal inference.",
                "Independence groups are caller-declared labels and are not verified as independent studies, cohorts, authors, or institutions.",
                "Agreement, contradiction, and mixed labels are structured screening results, not adjudications of scientific truth.",
                "Inferred annotations and graph edges are explicitly distinguished and are not counted as direct findings.",
                "Crossref metadata and abstract availability do not establish peer review, full-text access, methodological quality, or comprehensive literature coverage."]}
        previous_row = self.db.execute("SELECT record_hash FROM literature_synthesis_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous = previous_row[0] if previous_row else GENESIS
        record_hash = _digest({"report":report,"previous_hash":previous})
        with self.db:
            self.db.execute("INSERT INTO literature_synthesis_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                (report["report_id"],_canonical(report),previous,record_hash,created))
        return {**report,"previous_hash":previous,"record_hash":record_hash}

    def verify_ledger(self):
        previous, checked = GENESIS, 0
        for raw, prev, stored in self.db.execute("SELECT report_json,previous_hash,record_hash FROM literature_synthesis_reports ORDER BY seq"):
            if prev != previous or _digest({"report":json.loads(raw),"previous_hash":prev}) != stored:
                return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous, checked = stored, checked + 1
        return {"valid":True,"records_checked":checked,"head_hash":previous}

    def close(self):
        self.db.close()
