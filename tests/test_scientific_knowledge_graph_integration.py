import unittest

from imia.scientific_knowledge_graph_integration import (
    ScientificKnowledgeGraphIntegrator, KnowledgeGraphIntegrationError,
)


def reports():
    retrieval = {
        "schema": "imia.crossref-literature-retrieval/1.0", "report_id": "R1",
        "records": [
            {"source_id": "S1", "title": "Biology paper", "doi": "10.1/a",
             "url": "https://example.org/a", "record_digest": "a" * 64,
             "disciplines": ["biology"]},
            {"source_id": "S2", "title": "Physics paper", "doi": "10.1/b",
             "url": "https://example.org/b", "record_digest": "b" * 64,
             "disciplines": ["physics"]},
        ],
    }
    synthesis = {
        "schema": "imia.literature-synthesis-evidence-mapping/1.0",
        "report_id": "Y1", "retrieval_report_id": "R1",
        "knowledge_graph": {
            "nodes": [
                {"node_id": "claim:C1", "node_type": "ANNOTATED_CLAIM",
                 "excerpt": "A affects B", "evidence_mode": "DIRECT", "polarity": "SUPPORTS"},
                {"node_id": "claim:C2", "node_type": "ANNOTATED_CLAIM",
                 "excerpt": "B affects C", "evidence_mode": "INFERRED", "polarity": "CONTRADICTS"},
                {"node_id": "direction:D1", "node_type": "RESEARCH_DIRECTION"},
            ],
            "edges": [
                {"source": "source:S1", "target": "claim:C1",
                 "relation": "SOURCE_OF", "evidence_mode": "DIRECT"},
                {"source": "source:S2", "target": "claim:C2",
                 "relation": "SOURCE_OF", "evidence_mode": "INFERRED"},
                {"source": "claim:C1", "target": "direction:D1",
                 "relation": "MAPS_TO_DIRECTION", "evidence_mode": "DIRECT"},
            ],
        },
        "dependency_edges": [
            {"source": "direction:D1", "target": "claim:C1",
             "evidence_mode": "DIRECT", "rationale": "Explicitly declared by upstream reviewer"}
        ],
    }
    concepts = [
        {"concept_id": "BIO:A", "preferred_label": "A", "aliases": [], "domain": "biology"},
        {"concept_id": "SHARED:B", "preferred_label": "B", "aliases": [], "domain": "shared"},
        {"concept_id": "PHY:C", "preferred_label": "C", "aliases": [], "domain": "physics"},
    ]
    def aligned(cid, subject, obj):
        return {"claim_id": cid, "alignment_status": "NORMALIZED_CANDIDATE",
                "normalized_terms": {
                    "subject": {"normalized_concept_id": subject, "original_term": subject, "mapping_status": "MAPPED_EXACT_ALIAS"},
                    "predicate": {"normalized_concept_id": None},
                    "object": {"normalized_concept_id": obj, "original_term": obj, "mapping_status": "MAPPED_EXACT_ALIAS"},
                },
                "normalized_proposition_key": [subject, "REL", obj, "scope"],
                "scope": {"original": "adult", "normalized_exact_label": "adult"},
                "quantity": {"mapping_status": "NOT_PROVIDED"}}
    alignment = {
        "schema": "imia.semantic-claim-alignment/1.0", "report_id": "A1",
        "ontology_version": "ontology-1", "ontology_concepts": concepts,
        "normalized_claims": [aligned("C1", "BIO:A", "SHARED:B"),
                              aligned("C2", "SHARED:B", "PHY:C")],
        "candidate_alignments": [],
    }
    return retrieval, synthesis, alignment


class ScientificKnowledgeGraphIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.engine = ScientificKnowledgeGraphIntegrator()
        self.inputs = reports()

    def tearDown(self):
        self.engine.close()

    def run_build(self):
        return self.engine.integrate(integration_id="I1",
            retrieval_report=self.inputs[0], synthesis_report=self.inputs[1],
            alignment_report=self.inputs[2])

    def test_integrates_sources_claims_and_concepts(self):
        report = self.run_build()
        types = {n["node_type"] for n in report["graph"]["nodes"]}
        self.assertTrue({"SOURCE", "CLAIM", "SCIENTIFIC_CONCEPT"} <= types)

    def test_preserves_upstream_report_digests(self):
        report = self.run_build()
        self.assertEqual(set(report["upstream_reports"]), {
            "retrieval_report_id", "synthesis_report_id", "alignment_report_id",
            "retrieval_digest", "synthesis_digest", "alignment_digest"})

    def test_links_claims_to_normalized_concepts(self):
        report = self.run_build()
        relations = {e["relation"] for e in report["graph"]["edges"]}
        self.assertIn("HAS_SUBJECT", relations)
        self.assertIn("HAS_OBJECT", relations)

    def test_cross_disciplinary_shared_concept_is_candidate_only(self):
        report = self.run_build()
        self.assertTrue(report["cross_disciplinary_candidates"])
        self.assertEqual(report["cross_disciplinary_candidates"][0]["status"],
                         "CANDIDATE_SHARED_CONCEPT_REQUIRES_EXPERT_REVIEW")

    def test_support_contradiction_and_explicit_dependency_are_distinct(self):
        report = self.run_build()
        edges = report["graph"]["edges"]
        relations = {edge["relation"] for edge in edges}
        self.assertIn("SUPPORTS", relations)
        self.assertIn("CONTRADICTS", relations)
        self.assertIn("DEPENDS_ON", relations)
        contradiction = next(edge for edge in edges if edge["relation"] == "CONTRADICTS")
        self.assertEqual(contradiction["evidence_mode"], "INFERRED")

    def test_missing_intermediate_link_generates_unverified_hypothesis(self):
        report = self.run_build()
        self.assertTrue(report["knowledge_gaps"])
        self.assertEqual(report["hypotheses"][0]["status"], "UNVERIFIED_HYPOTHESIS")
        self.assertFalse(report["hypotheses"][0]["causal_claim"])

    def test_inferred_relationship_never_becomes_direct(self):
        report = self.run_build()
        inferred = [e for e in report["graph"]["edges"] if e["evidence_mode"] == "INFERRED"]
        self.assertTrue(inferred)
        self.assertTrue(all(e["review_status"] == "UNREVIEWED" for e in inferred))

    def test_original_claim_terms_and_ontology_version_are_retained(self):
        report = self.run_build()
        concept = next(n for n in report["graph"]["nodes"]
                       if n["node_type"] == "SCIENTIFIC_CONCEPT")
        self.assertEqual(concept["metadata"]["ontology_version"], "ontology-1")

    def test_graph_validation_rejects_missing_endpoints(self):
        graph = {"schema_version": 2, "nodes": [],
                 "edges": [{"source": "missing", "target": "also-missing",
                            "relation": "SUPPORTS", "evidence_mode": "DIRECT",
                            "review_status": "UNREVIEWED"}]}
        self.assertIn("edge endpoint is missing",
                      ScientificKnowledgeGraphIntegrator.validate_graph(graph))

    def test_rejects_wrong_report_schema(self):
        self.inputs[0]["schema"] = "wrong"
        with self.assertRaises(KnowledgeGraphIntegrationError):
            self.run_build()

    def test_rejects_mismatched_retrieval_reference(self):
        self.inputs[1]["retrieval_report_id"] = "OTHER"
        with self.assertRaises(KnowledgeGraphIntegrationError):
            self.run_build()

    def test_rejects_claim_with_unknown_source(self):
        self.inputs[1]["knowledge_graph"]["edges"][0]["source"] = "source:missing"
        with self.assertRaises(KnowledgeGraphIntegrationError):
            self.run_build()

    def test_candidate_alignment_is_not_semantic_proof(self):
        report = self.run_build()
        self.assertFalse(report["governance"]["inferred_relationships_are_evidence"])
        self.assertFalse(report["governance"]["claim_or_evidence_state_changed"])

    def test_append_only_ledger_verifies(self):
        self.run_build()
        self.run_build()
        self.assertTrue(self.engine.verify_ledger()["valid"])
        self.assertEqual(self.engine.verify_ledger()["records_checked"], 2)

    def test_ledger_rejects_mutation(self):
        self.run_build()
        with self.assertRaises(Exception):
            self.engine.db.execute("DELETE FROM scientific_knowledge_graph_reports")


if __name__ == "__main__":
    unittest.main()
