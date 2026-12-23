import unittest
from imia.autonomous_causal_discovery import (
    CausalDiscoveryEngine, CausalDiscoveryError,
)


def sample_model():
    return {
        "variables": [
            {"variable_id": "U", "label": "baseline factor"},
            {"variable_id": "X", "label": "exposure"},
            {"variable_id": "M", "label": "intermediate"},
            {"variable_id": "Y", "label": "outcome"},
        ],
        "edges": [
            {"source": "U", "target": "X", "kind": "CAUSAL_CANDIDATE", "causal_status": "UNVERIFIED", "evidence_refs": []},
            {"source": "U", "target": "Y", "kind": "CAUSAL_CANDIDATE", "causal_status": "UNVERIFIED", "evidence_refs": []},
            {"source": "X", "target": "M", "kind": "MECHANISTIC_CANDIDATE", "causal_status": "PROPOSED", "evidence_refs": []},
            {"source": "M", "target": "Y", "kind": "CAUSAL_CANDIDATE", "causal_status": "UNVERIFIED", "evidence_refs": []},
        ],
    }


def graph_report():
    return {"schema": "imia.scientific-knowledge-graph-integration/1.0",
            "report_id": "KG-1", "graph": {"nodes": [], "edges": []}}


class CausalDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.engine = CausalDiscoveryEngine()

    def tearDown(self):
        self.engine.close()

    def test_validates_acyclic_candidate_model(self):
        self.assertEqual(CausalDiscoveryEngine.validate_model(sample_model()), [])

    def test_rejects_directed_cycle(self):
        model = sample_model()
        model["edges"].append({"source": "Y", "target": "X", "kind": "CAUSAL_CANDIDATE"})
        self.assertIn("causal graph contains a directed cycle",
                      CausalDiscoveryEngine.validate_model(model))

    def test_rejects_unknown_edge_endpoint(self):
        model = sample_model()
        model["edges"].append({"source": "missing", "target": "Y", "kind": "ASSOCIATION"})
        self.assertIn("edge references an unknown variable",
                      CausalDiscoveryEngine.validate_model(model))

    def test_rejects_duplicate_variables(self):
        model = sample_model()
        model["variables"].append({"variable_id": "X"})
        self.assertIn("variable identifiers must be unique",
                      CausalDiscoveryEngine.validate_model(model))

    def test_screens_common_ancestor_candidates(self):
        result = CausalDiscoveryEngine.screen_confounders(sample_model(), "X", "Y")
        self.assertEqual(result["potential_common_causes"], ["U"])
        self.assertFalse(result["adjustment_set_identified"])

    def test_association_only_edges_do_not_create_directed_confounder_paths(self):
        model = {"variables": [{"variable_id": "U"}, {"variable_id": "X"}, {"variable_id": "Y"}],
                 "edges": [{"source": "U", "target": "X", "kind": "ASSOCIATION"},
                           {"source": "U", "target": "Y", "kind": "ASSOCIATION"}]}
        result = CausalDiscoveryEngine.screen_confounders(model, "X", "Y")
        self.assertEqual(result["potential_common_causes"], [])

    def test_does_not_call_common_ancestor_a_proven_confounder(self):
        result = CausalDiscoveryEngine.screen_confounders(sample_model(), "X", "Y")
        self.assertEqual(result["status"], "POTENTIAL_CONFOUNDERS_REQUIRE_DOMAIN_REVIEW")

    def test_reconstructs_candidate_paths_without_accepting_mechanism(self):
        result = CausalDiscoveryEngine.reconstruct_mechanism(sample_model(), "X", "Y")
        self.assertEqual(result["candidate_paths"], [["X", "M", "Y"]])
        self.assertFalse(result["mechanism_established"])

    def test_model_comparison_does_not_invent_ranking(self):
        result = CausalDiscoveryEngine.compare_models([
            {"model_id": "A", "diagnostics": {"AIC": 12.4}},
            {"model_id": "B", "diagnostics": {"AIC": 13.1}},
        ])
        self.assertIsNone(result["ranking"])

    def test_counterfactual_is_plan_not_estimate(self):
        result = CausalDiscoveryEngine.build_counterfactual_plan(
            "X", "Y", 1, [])
        self.assertEqual(result["status"], "COUNTERFACTUAL_NOT_COMPUTED")
        self.assertIsNone(result["estimated_effect"])

    def test_rejects_unknown_assumption_type(self):
        with self.assertRaises(CausalDiscoveryError):
            self.engine._assess_assumptions([{
                "type": "MAGIC", "statement": "unsupported"}])

    def test_analyzes_and_preserves_upstream_graph_digest(self):
        report = self.engine.analyze(
            campaign_id="C-1", graph_report=graph_report(),
            causal_model=sample_model(), assumptions=[],
            exposure="X", outcome="Y", intervention_value=1)
        self.assertEqual(report["upstream"]["knowledge_graph_report_id"], "KG-1")
        self.assertEqual(report["schema"], "imia.autonomous-causal-discovery/1.0")

    def test_hypothesis_remains_unverified(self):
        report = self.engine.analyze(
            campaign_id="C-1", graph_report=graph_report(),
            causal_model=sample_model(), assumptions=[],
            exposure="X", outcome="Y")
        self.assertEqual(report["research_hypotheses"][0]["status"], "UNVERIFIED_HYPOTHESIS")
        self.assertFalse(report["governance"]["causal_claim_accepted"])

    def test_rejects_unrecognized_graph_report(self):
        with self.assertRaises(CausalDiscoveryError):
            self.engine.analyze(campaign_id="C", graph_report={"schema": "wrong"},
                causal_model=sample_model(), assumptions=[], exposure="X", outcome="Y")

    def test_requires_exposure_and_outcome_in_model(self):
        with self.assertRaises(CausalDiscoveryError):
            CausalDiscoveryEngine.reconstruct_mechanism(sample_model(), "unknown", "Y")

    def test_append_only_ledger_verifies(self):
        for _ in range(2):
            self.engine.analyze(campaign_id="C", graph_report=graph_report(),
                causal_model=sample_model(), assumptions=[], exposure="X", outcome="Y")
        self.assertEqual(self.engine.verify_ledger()["records_checked"], 2)
        self.assertTrue(self.engine.verify_ledger()["valid"])

    def test_ledger_rejects_deletion(self):
        self.engine.analyze(campaign_id="C", graph_report=graph_report(),
            causal_model=sample_model(), assumptions=[], exposure="X", outcome="Y")
        with self.assertRaises(Exception):
            self.engine.db.execute("DELETE FROM causal_discovery_reports")


if __name__ == "__main__":
    unittest.main()
