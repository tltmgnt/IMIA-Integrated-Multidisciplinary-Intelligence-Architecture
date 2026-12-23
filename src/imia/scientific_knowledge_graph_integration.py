"""Integrate literature, synthesis, and semantic-alignment reports into an auditable graph.

All graph relationships retain provenance and an evidence mode. Candidate links,
cross-disciplinary bridges, gaps, and hypotheses are inferences, never accepted
scientific evidence or causal conclusions.
"""
import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone


class KnowledgeGraphIntegrationError(ValueError):
    """Invalid upstream report or graph integration input."""


GENESIS = "0" * 64
RELATIONSHIPS = {
    "RETRIEVED", "SOURCE_OF", "HAS_SUBJECT", "HAS_PREDICATE", "HAS_OBJECT",
    "NORMALIZES_TO", "ABOUT_PROPOSITION", "CANDIDATE_ALIGN", "SUPPORTS",
    "CONTRADICTS", "UNCERTAINTY_RECORDED", "DEPENDS_ON", "MAPS_TO_DIRECTION", "CROSS_DISCIPLINARY_CANDIDATE",
    "POSSIBLE_CHAIN", "GAP_IDENTIFIED", "PROPOSES_HYPOTHESIS",
}
EVIDENCE_MODES = {"DIRECT", "INFERRED"}
REVIEW_STATES = {"UNREVIEWED", "REVIEWED"}


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise KnowledgeGraphIntegrationError("reports must contain finite JSON-compatible data")


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise KnowledgeGraphIntegrationError(field + " must be non-empty text")
    return value.strip()


def _node(node_id, node_type, label, **metadata):
    return {"node_id": node_id, "node_type": node_type, "label": label,
            "metadata": metadata}


def _edge(source, target, relation, *, evidence_mode="DIRECT",
          review_status="UNREVIEWED", provenance=None, **metadata):
    if relation not in RELATIONSHIPS:
        raise KnowledgeGraphIntegrationError("unsupported relationship: " + relation)
    if evidence_mode not in EVIDENCE_MODES:
        raise KnowledgeGraphIntegrationError("invalid evidence_mode")
    if review_status not in REVIEW_STATES:
        raise KnowledgeGraphIntegrationError("invalid review_status")
    return {"source": source, "target": target, "relation": relation,
            "evidence_mode": evidence_mode, "review_status": review_status,
            "provenance": list(provenance or []), "metadata": metadata}


class ScientificKnowledgeGraphIntegrator:
    """Build a deterministic graph from M32 retrieval, M33 synthesis, and M34 alignment."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS scientific_knowledge_graph_reports (
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TRIGGER IF NOT EXISTS scientific_graph_no_update
        BEFORE UPDATE ON scientific_knowledge_graph_reports
        BEGIN SELECT RAISE(ABORT, 'append-only scientific graph ledger'); END;
        CREATE TRIGGER IF NOT EXISTS scientific_graph_no_delete
        BEFORE DELETE ON scientific_knowledge_graph_reports
        BEGIN SELECT RAISE(ABORT, 'append-only scientific graph ledger'); END;
        """)
        self.db.commit()

    @staticmethod
    def _validate_reports(retrieval_report, synthesis_report, alignment_report):
        for report, schema, name in (
            (retrieval_report, "crossref-literature-retrieval/1.0", "retrieval_report"),
            (synthesis_report, "literature-synthesis-evidence-mapping/1.0", "synthesis_report"),
            (alignment_report, "semantic-claim-alignment/1.0", "alignment_report"),
        ):
            if not isinstance(report, dict) or report.get("schema") != "imia." + schema:
                raise KnowledgeGraphIntegrationError(name + " has an unsupported schema")
            _text(report.get("report_id"), name + ".report_id")
        if synthesis_report.get("retrieval_report_id") != retrieval_report["report_id"]:
            raise KnowledgeGraphIntegrationError("synthesis report does not reference retrieval report")
        records = retrieval_report.get("records")
        graph = synthesis_report.get("knowledge_graph")
        claims = alignment_report.get("normalized_claims")
        concepts = alignment_report.get("ontology_concepts")
        if not isinstance(records, list) or not isinstance(graph, dict):
            raise KnowledgeGraphIntegrationError("upstream retrieval or synthesis payload is incomplete")
        if not isinstance(graph.get("nodes"), list) or not isinstance(graph.get("edges"), list):
            raise KnowledgeGraphIntegrationError("synthesis knowledge_graph requires nodes and edges")
        if not isinstance(claims, list) or not isinstance(concepts, list):
            raise KnowledgeGraphIntegrationError("alignment report requires normalized_claims and ontology_concepts")
        return records, graph, claims, concepts

    def integrate(self, *, integration_id, retrieval_report, synthesis_report,
                  alignment_report, now=None):
        integration_id = _text(integration_id, "integration_id")
        records, synthesis_graph, aligned_claims, concepts = self._validate_reports(
            retrieval_report, synthesis_report, alignment_report)
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise KnowledgeGraphIntegrationError("now must be timezone-aware")
        created = timestamp.astimezone(timezone.utc).isoformat()

        nodes, edges, node_ids, edge_keys = [], [], set(), set()
        def add_node(item):
            if item["node_id"] in node_ids:
                return
            node_ids.add(item["node_id"])
            nodes.append(item)
        def add_edge(item):
            key = (item["source"], item["target"], item["relation"])
            if key not in edge_keys:
                edge_keys.add(key)
                edges.append(item)

        retrieval_id = retrieval_report["report_id"]
        synthesis_id = synthesis_report["report_id"]
        alignment_id = alignment_report["report_id"]
        add_node(_node("retrieval:" + retrieval_id, "RETRIEVAL_REPORT",
                       "Literature retrieval report", report_id=retrieval_id,
                       report_digest=_digest(retrieval_report)))
        add_node(_node("synthesis:" + synthesis_id, "SYNTHESIS_REPORT",
                       "Literature synthesis report", report_id=synthesis_id,
                       report_digest=_digest(synthesis_report)))
        add_node(_node("alignment:" + alignment_id, "ALIGNMENT_REPORT",
                       "Semantic alignment report", report_id=alignment_id,
                       report_digest=_digest(alignment_report)))
        add_edge(_edge("retrieval:" + retrieval_id, "synthesis:" + synthesis_id,
                       "RETRIEVED", provenance=[retrieval_id, synthesis_id]))
        add_edge(_edge("synthesis:" + synthesis_id, "alignment:" + alignment_id,
                       "ABOUT_PROPOSITION", provenance=[synthesis_id, alignment_id],
                       note="Reports are linked by this integration; no equivalence is implied."))

        source_by_id = {}
        for record in records:
            sid = _text(record.get("source_id"), "record.source_id")
            if sid in source_by_id:
                raise KnowledgeGraphIntegrationError("duplicate source_id: " + sid)
            source_by_id[sid] = record
            source_node = "source:" + sid
            add_node(_node(source_node, "SOURCE", _text(record.get("title"), "source.title"),
                           source_id=sid, doi=record.get("doi"), url=record.get("url"),
                           record_digest=record.get("record_digest"),
                           disciplines=record.get("disciplines") or [],
                           provenance_report_id=retrieval_id))
            add_edge(_edge("retrieval:" + retrieval_id, source_node, "RETRIEVED",
                           provenance=[retrieval_id],
                           source_record_digest=record.get("record_digest")))

        synthesis_nodes = {n.get("node_id"): n for n in synthesis_graph["nodes"]
                           if isinstance(n, dict) and isinstance(n.get("node_id"), str)}
        synthesis_claims = {}
        # Preserve non-claim synthesis nodes (notably research directions and
        # proposition scopes) so all valid upstream edges remain traceable.
        for raw in synthesis_graph["nodes"]:
            if not isinstance(raw, dict) or raw.get("node_type") == "ANNOTATED_CLAIM":
                continue
            raw_id = raw.get("node_id")
            if not isinstance(raw_id, str) or not raw_id:
                raise KnowledgeGraphIntegrationError("synthesis graph node has invalid node_id")
            attrs = {k: v for k, v in raw.items() if k not in {"node_id", "node_type"}}
            add_node(_node(raw_id, "SYNTHESIS_" + str(raw.get("node_type", "UNKNOWN")),
                           raw_id, **attrs, provenance_report_id=synthesis_id))
        for raw in synthesis_graph["nodes"]:
            if raw.get("node_type") != "ANNOTATED_CLAIM":
                continue
            cid = _text(raw.get("node_id"), "synthesis claim node_id")
            if not cid.startswith("claim:"):
                raise KnowledgeGraphIntegrationError("unexpected synthesis claim identifier")
            claim_id = cid.split(":", 1)[1]
            synthesis_claims[claim_id] = raw
            attrs = {k: v for k, v in raw.items() if k not in {"node_id", "node_type"}}
            add_node(_node(cid, "CLAIM", attrs.get("excerpt") or claim_id,
                           **attrs, provenance_report_id=synthesis_id))
            source_edges = [e for e in synthesis_graph["edges"]
                            if e.get("target") == cid and e.get("relation") == "SOURCE_OF"]
            for edge in source_edges:
                sid = str(edge.get("source", "")).removeprefix("source:")
                if sid not in source_by_id:
                    raise KnowledgeGraphIntegrationError("claim references unknown source: " + sid)
                add_edge(_edge("source:" + sid, cid, "SOURCE_OF",
                               evidence_mode=edge.get("evidence_mode", "DIRECT"),
                               provenance=[retrieval_id, synthesis_id],
                               source_record_digest=source_by_id[sid].get("record_digest")))

        concept_by_id = {}
        for concept in concepts:
            cid = _text(concept.get("concept_id"), "concept.concept_id")
            if cid in concept_by_id:
                raise KnowledgeGraphIntegrationError("duplicate ontology concept_id: " + cid)
            concept_by_id[cid] = concept
            add_node(_node("concept:" + cid, "SCIENTIFIC_CONCEPT",
                           _text(concept.get("preferred_label"), "concept.preferred_label"),
                           concept_id=cid, aliases=concept.get("aliases", []),
                           domain=concept.get("domain", "unspecified"),
                           ontology_version=alignment_report.get("ontology_version"),
                           provenance_report_id=alignment_id))

        aligned_by_id = {}
        for claim in aligned_claims:
            claim_id = _text(claim.get("claim_id"), "aligned claim_id")
            if claim_id in aligned_by_id:
                raise KnowledgeGraphIntegrationError("duplicate aligned claim_id: " + claim_id)
            aligned_by_id[claim_id] = claim
            if claim_id not in synthesis_claims:
                continue
            claim_node = "claim:" + claim_id
            normalized_terms = claim.get("normalized_terms", {})
            for role in ("subject", "predicate", "object"):
                term = normalized_terms.get(role, {})
                concept_id = term.get("normalized_concept_id")
                if concept_id is None:
                    continue
                if concept_id not in concept_by_id:
                    raise KnowledgeGraphIntegrationError("normalized claim references unknown concept")
                add_edge(_edge(claim_node, "concept:" + concept_id,
                               "HAS_" + role.upper(), provenance=[alignment_id, synthesis_id],
                               original_term=term.get("original_term"),
                               mapping_status=term.get("mapping_status")))
            proposition_key = claim.get("normalized_proposition_key")
            if proposition_key is not None:
                pid = "proposition:" + _digest({"key": proposition_key,
                    "scope": claim.get("scope", {}).get("normalized_exact_label")})[:24]
                add_node(_node(pid, "NORMALIZED_PROPOSITION",
                               "Normalized proposition candidate",
                               normalized_proposition_key=proposition_key,
                               scope=claim.get("scope", {}).get("original"),
                               scope_equivalence_verified=False,
                               quantity=claim.get("quantity"),
                               provenance_report_id=alignment_id))
                evidence_mode = synthesis_claims[claim_id].get("evidence_mode", "DIRECT")
                add_edge(_edge(claim_node, pid, "ABOUT_PROPOSITION",
                               evidence_mode=evidence_mode,
                               provenance=[synthesis_id, alignment_id],
                               semantic_equivalence_verified=False))
                polarity = synthesis_claims[claim_id].get("polarity", "UNSPECIFIED")
                if polarity in {"SUPPORTS", "CONTRADICTS"}:
                    add_edge(_edge(claim_node, pid, polarity,
                                   evidence_mode=evidence_mode,
                                   provenance=[synthesis_id],
                                   annotation_polarity=polarity,
                                   scientific_truth_adjudicated=False))
                else:
                    add_edge(_edge(claim_node, pid, "UNCERTAINTY_RECORDED",
                                   evidence_mode="INFERRED",
                                   provenance=[synthesis_id, alignment_id],
                                   annotation_polarity=polarity,
                                   alignment_status=claim.get("alignment_status"),
                                   quantity_status=claim.get("quantity", {}).get("mapping_status"),
                                   scope_equivalence_verified=False))
        for candidate in alignment_report.get("candidate_alignments", []):
            if not isinstance(candidate, dict):
                continue
            members = candidate.get("claim_ids", [])
            if not isinstance(members, list):
                continue
            for left_index, left in enumerate(members):
                for right in members[left_index + 1:]:
                    if left in synthesis_claims and right in synthesis_claims:
                        add_edge(_edge("claim:" + left, "claim:" + right,
                            "CANDIDATE_ALIGN", evidence_mode="INFERRED",
                            provenance=[alignment_id],
                            semantic_equivalence_verified=False,
                            scope_equivalence_verified=candidate.get("scope_equivalence_verified", False),
                            quantity_comparison=candidate.get("quantity_comparison", {})))

        # Import optional caller-declared dependency edges only. The adapter
        # never fabricates dependency or causal links from graph proximity.
        for dependency in synthesis_report.get("dependency_edges", []):
            if not isinstance(dependency, dict):
                raise KnowledgeGraphIntegrationError("dependency_edges must contain objects")
            source, target = dependency.get("source"), dependency.get("target")
            if source not in node_ids or target not in node_ids:
                raise KnowledgeGraphIntegrationError("declared dependency references an unknown node")
            add_edge(_edge(source, target, "DEPENDS_ON",
                           evidence_mode=dependency.get("evidence_mode", "DIRECT"),
                           review_status="UNREVIEWED",
                           provenance=[synthesis_id],
                           rationale=dependency.get("rationale", "")))

        for raw in synthesis_graph["edges"]:
            if not isinstance(raw, dict):
                continue
            relation = raw.get("relation")
            if relation not in {"SUPPORTS", "CONTRADICTS", "MAPS_TO_DIRECTION"}:
                continue
            source, target = raw.get("source"), raw.get("target")
            if source in node_ids and target in node_ids:
                add_edge(_edge(source, target, relation,
                    evidence_mode=raw.get("evidence_mode", "DIRECT"),
                    provenance=[synthesis_id]))

        # Candidate cross-disciplinary bridges require a shared normalized concept
        # observed in claims from distinct source discipline labels.
        concept_sources = {}
        for claim_id, claim in aligned_by_id.items():
            if claim_id not in synthesis_claims:
                continue
            attrs = synthesis_claims[claim_id]
            source_edges = [e for e in synthesis_graph["edges"]
                            if e.get("target") == "claim:" + claim_id and e.get("relation") == "SOURCE_OF"]
            disciplines = set()
            for edge in source_edges:
                sid = str(edge.get("source", "")).removeprefix("source:")
                disciplines.update(source_by_id.get(sid, {}).get("disciplines") or [])
            terms = claim.get("normalized_terms", {})
            for role in ("subject", "predicate", "object"):
                concept_id = terms.get(role, {}).get("normalized_concept_id")
                if concept_id:
                    concept_sources.setdefault(concept_id, set()).update(disciplines)
        cross_disciplinary = []
        for concept_id, disciplines in sorted(concept_sources.items()):
            if len(disciplines) > 1:
                item = {"concept_id": concept_id, "disciplines": sorted(disciplines),
                        "status": "CANDIDATE_SHARED_CONCEPT_REQUIRES_EXPERT_REVIEW"}
                cross_disciplinary.append(item)
                concept_node = "concept:" + concept_id
                for discipline in sorted(disciplines):
                    did = "discipline:" + _digest(discipline)[:16]
                    add_node(_node(did, "DISCIPLINE", discipline, discipline=discipline))
                    add_edge(_edge(concept_node, did, "CROSS_DISCIPLINARY_CANDIDATE",
                                   evidence_mode="INFERRED", provenance=[retrieval_id, alignment_id],
                                   review_required=True))

        # A shared normalized concept at the object/subject boundary suggests a
        # research question, not a causal edge. Keep the missing link explicit.
        role_claims = []
        for claim_id, claim in aligned_by_id.items():
            if claim_id not in synthesis_claims or claim.get("alignment_status") != "NORMALIZED_CANDIDATE":
                continue
            terms = claim.get("normalized_terms", {})
            subject = terms.get("subject", {}).get("normalized_concept_id")
            obj = terms.get("object", {}).get("normalized_concept_id")
            if subject and obj:
                role_claims.append((claim_id, subject, obj))
        gaps, hypotheses = [], []
        for left_id, left_subject, left_object in role_claims:
            for right_id, right_subject, right_object in role_claims:
                if left_id == right_id or left_object != right_subject:
                    continue
                gap_id = "gap:" + _digest([left_id, right_id, left_object])[:20]
                hypothesis_id = "hypothesis:" + _digest([left_id, right_id, left_object])[:20]
                gap = {"gap_id": gap_id, "type": "UNVERIFIED_RELATIONAL_CHAIN",
                       "claim_ids": [left_id, right_id], "intermediate_concept_id": left_object,
                       "status": "CANDIDATE_GAP_REQUIRES_REVIEW",
                       "causal_link_established": False}
                hypothesis = {"hypothesis_id": hypothesis_id,
                    "statement": "Test whether the relationship reported in " + left_id +
                                 " is relevant to the relationship reported in " + right_id +
                                 " through concept " + left_object + ".",
                    "originating_gap_id": gap_id, "claim_ids": [left_id, right_id],
                    "status": "UNVERIFIED_HYPOTHESIS", "evidence_mode": "INFERRED",
                    "causal_claim": False, "requires_expert_review": True}
                if gap_id not in {g["gap_id"] for g in gaps}:
                    gaps.append(gap)
                    hypotheses.append(hypothesis)
                    add_node(_node(gap_id, "KNOWLEDGE_GAP", gap["type"],
                                   claim_ids=gap["claim_ids"],
                                   intermediate_concept_id=left_object))
                    add_node(_node(hypothesis_id, "HYPOTHESIS", hypothesis["statement"],
                                   status=hypothesis["status"], evidence_mode="INFERRED",
                                   requires_expert_review=True, causal_claim=False))
                    add_edge(_edge("claim:" + left_id, gap_id, "GAP_IDENTIFIED",
                                   evidence_mode="INFERRED", provenance=[alignment_id, synthesis_id]))
                    add_edge(_edge("claim:" + right_id, gap_id, "GAP_IDENTIFIED",
                                   evidence_mode="INFERRED", provenance=[alignment_id, synthesis_id]))
                    add_edge(_edge(gap_id, hypothesis_id, "PROPOSES_HYPOTHESIS",
                                   evidence_mode="INFERRED", provenance=[alignment_id, synthesis_id]))

        graph = {"schema_version": 2,
                 "nodes": sorted(nodes, key=lambda n: n["node_id"]),
                 "edges": sorted(edges, key=lambda e: (e["source"], e["target"], e["relation"]))}
        errors = self.validate_graph(graph)
        if errors:
            raise KnowledgeGraphIntegrationError("graph validation failed: " + "; ".join(errors))
        report = {
            "schema": "imia.scientific-knowledge-graph-integration/1.0",
            "report_id": str(uuid.uuid4()), "integration_id": integration_id,
            "created_at": created,
            "upstream_reports": {
                "retrieval_report_id": retrieval_id, "synthesis_report_id": synthesis_id,
                "alignment_report_id": alignment_id,
                "retrieval_digest": _digest(retrieval_report),
                "synthesis_digest": _digest(synthesis_report),
                "alignment_digest": _digest(alignment_report)},
            "graph": graph, "cross_disciplinary_candidates": cross_disciplinary,
            "knowledge_gaps": gaps, "hypotheses": hypotheses,
            "counts": {"nodes": len(nodes), "edges": len(edges),
                       "sources": len(source_by_id), "claims": len(synthesis_claims),
                       "concepts": len(concept_by_id), "cross_disciplinary_candidates": len(cross_disciplinary),
                       "knowledge_gaps": len(gaps), "hypotheses": len(hypotheses)},
            "governance": {
                "source_provenance_preserved": True, "ontology_version_preserved": True,
                "original_claim_terms_preserved": True,
                "inferred_relationships_are_evidence": False,
                "hypotheses_accepted": False, "causality_established": False,
                "claim_or_evidence_state_changed": False, "human_review_required": True},
            "epistemic_limits": [
                "The graph integrates supplied reports; it does not independently authenticate publications or annotations.",
                "Ontology identifiers and aliases are registry mappings, not proof of author-intended semantic equivalence.",
                "Cross-disciplinary candidates are based on shared normalized concepts and source discipline metadata; they do not establish a scientific mechanism.",
                "A possible relational chain is a gap signal, not a causal path or mechanistic explanation.",
                "Generated hypotheses are unverified prompts for expert review and experimental design.",
                "No inferred relationship is promoted to direct evidence or an accepted claim.",
                "Missing graph edges may reflect incomplete inputs rather than missing scientific knowledge."]}
        previous_row = self.db.execute(
            "SELECT record_hash FROM scientific_knowledge_graph_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous = previous_row[0] if previous_row else GENESIS
        record_hash = _digest({"report": report, "previous_hash": previous})
        with self.db:
            self.db.execute(
                "INSERT INTO scientific_knowledge_graph_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                (report["report_id"], _canonical(report), previous, record_hash, created))
        return {**report, "previous_hash": previous, "record_hash": record_hash}

    @staticmethod
    def validate_graph(graph):
        errors = []
        if not isinstance(graph, dict) or graph.get("schema_version") != 2:
            return ["unsupported graph schema"]
        nodes, edges = graph.get("nodes"), graph.get("edges")
        if not isinstance(nodes, list) or not isinstance(edges, list):
            return ["nodes and edges must be lists"]
        ids = {n.get("node_id") for n in nodes if isinstance(n, dict)}
        if len(ids) != len(nodes):
            errors.append("node identifiers must be unique")
        for edge in edges:
            if not isinstance(edge, dict):
                errors.append("edge must be an object")
                continue
            if edge.get("source") not in ids or edge.get("target") not in ids:
                errors.append("edge endpoint is missing")
            if edge.get("relation") not in RELATIONSHIPS:
                errors.append("unsupported edge relationship")
            if edge.get("evidence_mode") not in EVIDENCE_MODES:
                errors.append("invalid edge evidence_mode")
            if edge.get("review_status") not in REVIEW_STATES:
                errors.append("invalid edge review_status")
            if edge.get("evidence_mode") == "INFERRED" and edge.get("review_status") == "REVIEWED":
                # Review is not acceptance; the edge remains inferred.
                continue
        return errors

    def verify_ledger(self):
        previous, checked = GENESIS, 0
        for raw, prev, stored in self.db.execute(
            "SELECT report_json,previous_hash,record_hash FROM scientific_knowledge_graph_reports ORDER BY seq"):
            if prev != previous or _digest({"report": json.loads(raw), "previous_hash": prev}) != stored:
                return {"valid": False, "records_checked": checked, "failed_sequence": checked + 1}
            previous, checked = stored, checked + 1
        return {"valid": True, "records_checked": checked, "head_hash": previous}

    def close(self):
        self.db.close()
