import tempfile
import unittest
from pathlib import Path

from m69_open_ended_research_loop import LoopPolicy
from m70_integrated_research_system import IntegratedResearchSystem


class IntegratedResearchSystemTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.temp.name) / "m70.sqlite")
        self.execution_calls = []
        self.review_calls = []

        def execute(context):
            self.execution_calls.append(context)
            return {"result": {"observed": "raw-output", "provenance_refs": ["dataset-1"]},
                    "execution_units": 2}

        def review(context):
            self.review_calls.append(context)
            return {
                "evidence_status": "SUPPORTED_IN_TESTED_CONDITIONS",
                "tect_assurance": {
                    "decision": "AUTHORIZED", "review_id": "review-1",
                    "evidence_refs": ["dataset-1"], "independent_review": True,
                    "counterexamples_considered": True, "scope": "test conditions A",
                },
            }

        self.system = IntegratedResearchSystem(
            self.path, execution_runner=execute, review_runner=review,
        )
        self.system.create_campaign("campaign-1", {
            "unresolved_items": [{
                "id": "gap-1", "kind": "evidence_gap", "description": "candidate effect",
                "domain": "materials", "novelty": 0.7, "uncertainty": 0.8,
                "feasibility": 0.6, "information_gain": 0.9,
                "evidence_needed": ["independent measurement"], "source_refs": ["src-1"],
            }],
        })

    def tearDown(self):
        self.system.close()
        self.temp.cleanup()

    def test_integrated_cycle_calls_external_boundaries_and_records_provenance(self):
        result = self.system.run("campaign-1", LoopPolicy(max_cycles=1, max_execution_units=10,
                                                           max_stage_calls=5))
        self.assertEqual(result["stop_reason"], "EVIDENCE_RESOLVED")
        self.assertEqual(len(self.execution_calls), 1)
        self.assertEqual(len(self.review_calls), 1)
        self.assertEqual(len(self.system.history("campaign-1")), 5)
        graph = self.system.provenance.snapshot()
        self.assertEqual(sum(n["kind"] == "SESSION" for n in graph["nodes"]), 1)
        self.assertEqual(sum(e["kind"] == "IN_SESSION" for e in graph["edges"]), 5)

    def test_unassured_supported_status_is_downgraded(self):
        self.system.review_runner = lambda context: {
            "evidence_status": "SUPPORTED_IN_TESTED_CONDITIONS",
            "tect_assurance": {"decision": "AUTHORIZED"},
        }
        result = self.system.run("campaign-1", LoopPolicy(max_cycles=1, max_execution_units=10,
                                                           max_stage_calls=5))
        self.assertEqual(result["evidence_status"], "UNVERIFIED")
        self.assertNotEqual(result["stop_reason"], "EVIDENCE_RESOLVED")

    def test_claim_transition_blocked_without_tect_assurance(self):
        calls = []
        self.system.claim_transition = lambda payload: calls.append(payload) or {"status": "APPLIED"}
        self.system.review_runner = lambda context: {
            "evidence_status": "INCONCLUSIVE", "claim_transition": {"claim_id": "c1", "state": "SUPPORTED"},
            "tect_assurance": {},
        }
        self.system.run("campaign-1", LoopPolicy(max_cycles=1, max_execution_units=10,
                                                  max_stage_calls=5))
        self.assertEqual(calls, [])
        event = self.system.assurance_history("campaign-1")[0]
        self.assertEqual(event["payload"]["claim_transition"]["status"], "BLOCKED")

    def test_claim_transition_runs_only_after_tect_gate(self):
        calls = []
        self.system.claim_transition = lambda payload: calls.append(payload) or {"status": "RECORDED"}
        self.system.review_runner = lambda context: {
            "evidence_status": "INCONCLUSIVE",
            "claim_transition": {"claim_id": "c1", "state": "UNDER_REVIEW"},
            "tect_assurance": {
                "decision": "AUTHORIZED", "review_id": "r-2", "evidence_refs": ["e-1"],
                "independent_review": True, "counterexamples_considered": True, "scope": "bounded",
            },
        }
        self.system.run("campaign-1", LoopPolicy(max_cycles=1, max_execution_units=10,
                                                  max_stage_calls=5))
        self.assertEqual(calls, [{"claim_id": "c1", "state": "UNDER_REVIEW"}])

    def test_m68_question_generation_is_connected(self):
        result = self.system.run("campaign-1", LoopPolicy(max_cycles=1, max_execution_units=10,
                                                           max_stage_calls=5))
        question_stage = self.system.history("campaign-1")[0]["output"]
        self.assertEqual(question_stage["count"], 1)
        self.assertEqual(question_stage["source"], "M68")

    def test_execution_budget_is_charged_from_external_runner(self):
        result = self.system.run("campaign-1", LoopPolicy(max_cycles=1, max_execution_units=2,
                                                           max_stage_calls=5))
        self.assertEqual(result["execution_units"], 2)
        self.assertEqual(result["stop_reason"], "BUDGET_EXHAUSTED")

    def test_invalid_tect_evidence_refs_fail_closed(self):
        self.assertFalse(IntegratedResearchSystem._tect_authorized({
            "decision": "AUTHORIZED", "review_id": "r", "evidence_refs": [],
            "independent_review": True, "counterexamples_considered": True, "scope": "x",
        }))


    def test_m64_hypothesis_engine_and_m65_design_engine_are_connected(self):
        context = {
            "hypothesis_inputs": {
                "evolution_id": "evo-1", "error_tolerance": 0.2,
                "hypotheses": [
                    {"hypothesis_id": "h1", "statement": "model one", "predictions": {"e1": 1.0}},
                    {"hypothesis_id": "h2", "statement": "model two", "predictions": {"e1": 2.0}},
                ],
                "evidence": [{"experiment_id": "e1", "observed_value": 1.1,
                              "provenance_id": "obs-1"}],
            },
            "experiment_design_inputs": {
                "design_id": "design-1", "priors": {"h1": 0.5, "h2": 0.5},
                "budget": 1.0,
                "experiments": [{
                    "experiment_id": "test-1",
                    "likelihoods": {
                        "yes": {"h1": 0.9, "h2": 0.2},
                        "no": {"h1": 0.1, "h2": 0.8},
                    },
                    "cost": 0.5, "risk": 0.1, "feasible": True,
                    "rationale": "discriminate hypotheses",
                }],
            },
        }
        self.system.create_campaign("campaign-2", context)
        self.system.run("campaign-2", LoopPolicy(max_cycles=1, max_execution_units=10,
                                                  max_stage_calls=5))
        history = self.system.history("campaign-2")
        self.assertEqual(history[1]["output"]["source"], "M64")
        self.assertEqual(history[1]["output"]["status"], "ASSESSED")
        self.assertEqual(history[2]["output"]["source"], "M65")
        self.assertEqual(history[2]["output"]["result"]["status"], "DESIGNED")

    def test_m67_transfer_proposal_is_connected(self):
        context = {
            "transfer_findings": [{
                "finding_id": "finding-1", "domain": "physics", "pattern_id": "pattern-1",
                "features": {"x": 1.0}, "mechanism": "test mechanism",
                "evidence_status": "SUPPORTED", "provenance_ids": ["source-1"],
            }],
            "transfer_requests": [{
                "candidate_id": "transfer-1", "source_finding_id": "finding-1",
                "target_domain": "biology", "feature_mapping": {"x": "y"},
                "hypothesis_statement": "pattern may transfer",
                "predictions": {"condition-1": 1.0}, "target_conditions": ["condition-1"],
                "receiving_features": {"y": 1.0},
            }],
        }
        self.system.create_campaign("campaign-3", context)
        self.system.run("campaign-3", LoopPolicy(max_cycles=1, max_execution_units=10,
                                                  max_stage_calls=5))
        execution_stage = self.system.history("campaign-3")[3]["output"]
        self.assertEqual(execution_stage["transfers"][0]["type"], "FINDING_REGISTERED")
        self.assertEqual(execution_stage["transfers"][1]["result"]["candidate_id"], "transfer-1:cycle:1")

    def test_multi_cycle_research_uses_distinct_component_record_ids(self):
        self.system.review_runner = lambda context: {
            "evidence_status": "INCONCLUSIVE",
            "tect_assurance": {},
        }
        result = self.system.run("campaign-1", LoopPolicy(max_cycles=2, max_execution_units=10,
                                                           max_stage_calls=10))
        self.assertEqual(result["cycles"], 2)
        self.assertEqual(len(self.system.history("campaign-1")), 10)


if __name__ == "__main__":
    unittest.main()
