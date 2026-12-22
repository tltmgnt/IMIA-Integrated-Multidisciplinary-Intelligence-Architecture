"""Synthetic tests for integrated research-to-proof evaluation."""
import unittest
from dataclasses import replace

from imia.integrated_research_proof_evaluation import (
    REQUIRED_COMPONENTS, ResearchProofBinding, assess_integrated_research_proof,
    make_component_evidence, validate_integrated_research_proof_assessment,
)

H, S, E = "a"*64, "b"*64, "c"*64


class IntegratedResearchProofEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.binding = ResearchProofBinding("riemann", "claim-1", "candidate-1",
                                            "RH-v1", 1, H, S)

    def all_components(self, binding=None):
        binding = binding or self.binding
        return tuple(make_component_evidence(component=name,
            state="RECORDED_COMPLETE", binding=binding, evidence_sha256=E)
            for name in REQUIRED_COMPONENTS)

    def test_all_components_ready_for_human_review(self):
        r = assess_integrated_research_proof("wf-1", self.binding, self.all_components())
        self.assertEqual(r.decision, "READY_FOR_FINAL_HUMAN_REVIEW")

    def test_missing_components_block(self):
        r = assess_integrated_research_proof("wf-1", self.binding, ())
        self.assertEqual(len(r.missing_components), len(REQUIRED_COMPONENTS))
        self.assertEqual(r.decision, "INCOMPLETE_OR_BLOCKED")

    def test_in_progress_component_blocks(self):
        items = list(self.all_components())
        items[0] = make_component_evidence(component=REQUIRED_COMPONENTS[0],
            state="IN_PROGRESS", binding=self.binding, evidence_sha256=E)
        self.assertNotEqual(assess_integrated_research_proof("wf", self.binding, items).decision,
                            "READY_FOR_FINAL_HUMAN_REVIEW")

    def test_stale_candidate_binding_detected(self):
        stale = replace(self.binding, candidate_id="other-candidate")
        r = assess_integrated_research_proof("wf", self.binding, self.all_components(stale))
        self.assertIn(REQUIRED_COMPONENTS[0], r.stale_components)

    def test_stale_statement_digest_detected(self):
        stale = replace(self.binding, statement_sha256=S)
        r = assess_integrated_research_proof("wf", self.binding, self.all_components(stale))
        self.assertTrue(r.stale_components)

    def test_stale_source_digest_detected(self):
        stale = replace(self.binding, source_sha256=H)
        r = assess_integrated_research_proof("wf", self.binding, self.all_components(stale))
        self.assertTrue(r.stale_components)

    def test_duplicate_components_rejected(self):
        items = self.all_components()
        with self.assertRaises(ValueError):
            assess_integrated_research_proof("wf", self.binding, items + items[:1])

    def test_unknown_component_rejected(self):
        with self.assertRaises(ValueError):
            make_component_evidence(component="UNKNOWN", state="RECORDED_COMPLETE",
                                    binding=self.binding, evidence_sha256=E)

    def test_invalid_component_state_rejected(self):
        with self.assertRaises(ValueError):
            make_component_evidence(component=REQUIRED_COMPONENTS[0], state="PROVEN",
                                    binding=self.binding, evidence_sha256=E)

    def test_component_digest_tampering_rejected(self):
        item = self.all_components()[0]
        with self.assertRaises(ValueError):
            assess_integrated_research_proof("wf", self.binding,
                (replace(item, state="FAILED"),) + self.all_components()[1:])

    def test_report_digest_and_invariants(self):
        r = assess_integrated_research_proof("wf", self.binding, self.all_components())
        validate_integrated_research_proof_assessment(r)
        with self.assertRaises(ValueError):
            validate_integrated_research_proof_assessment(replace(r, proof_validity="VERIFIED"))

    def test_component_blockers_propagate(self):
        items = list(self.all_components())
        items[0] = make_component_evidence(component=REQUIRED_COMPONENTS[0],
            state="RECORDED_COMPLETE", binding=self.binding, evidence_sha256=E,
            blockers=("manual review pending",))
        r = assess_integrated_research_proof("wf", self.binding, items)
        self.assertIn(REQUIRED_COMPONENTS[0] + ":manual review pending", r.blockers)

    def test_coverage_and_completion_are_separate(self):
        items = self.all_components()
        r = assess_integrated_research_proof("wf", self.binding, items[:-1])
        self.assertEqual(r.evidence_coverage, 8/9)
        self.assertEqual(r.workflow_completion, 8/9)


if __name__ == "__main__":
    unittest.main()
