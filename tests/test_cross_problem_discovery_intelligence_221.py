"""Synthetic tests for Milestone 221 discovery and hypothesis generation."""
import unittest
from dataclasses import replace

from imia.cross_problem_knowledge_transfer_219 import (
    KnowledgeTransfer, advance_transfer, build_transfer_ledger,
)
from imia.cross_problem_transfer_validation_220 import (
    TransferExperimentPlan, TransferExperimentResult, create_experiment_plan,
    start_experiment, record_experiment_result, record_independent_reproduction,
    build_validation_portfolio,
)
from imia.cross_problem_discovery_intelligence_221 import (
    EvidenceGap, advance_hypothesis, generate_hypotheses,
    validate_discovery_portfolio,
)

class Discovery221Tests(unittest.TestCase):
    def setUp(self):
        t = KnowledgeTransfer("t1", "riemann_hypothesis", "p_vs_np", "PROOF_TECHNIQUE",
            "artifact", "rev1", "test mapping", ("assumption A",), "target plan", "2026-12-22")
        t = advance_transfer(t, "MAPPED", evidence_ref="map")
        t = advance_transfer(t, "TARGET_TESTED", evidence_ref="target-test")
        t = advance_transfer(t, "INDEPENDENTLY_REPRODUCED", evidence_ref="repro")
        self.transfer = advance_transfer(t, "ACCEPTED_FOR_REUSE", evidence_ref="adjudication")
        self.ledger = build_transfer_ledger((self.transfer,))
        plan = TransferExperimentPlan("e1", "t1", "p_vs_np", "candidate lemma",
            "protocol", "baseline", "metric", 0.2, "control", "prereg", "2026-12-22")
        record = start_experiment(create_experiment_plan(self.transfer, plan))
        result = TransferExperimentResult("e1", "COUNTEREXAMPLE_FOUND", 0.1, 0.2,
            "result-evidence", ("counterexample-1",), ("finite test scope",))
        self.record = record_experiment_result(record, result)
        self.portfolio = build_validation_portfolio((self.record,), (self.transfer,))

    def build(self, gaps=()):
        return generate_hypotheses(self.ledger, self.portfolio, gaps)

    def test_counterexample_generates_hypothesis(self):
        p = self.build()
        self.assertEqual(p.hypotheses[0].hypothesis_type, "INVARIANT_REFINEMENT")

    def test_counterexample_preserved_as_contradiction(self):
        h = self.build().hypotheses[0]
        self.assertIn("counterexample-1", h.counterexample_refs)
        self.assertIn("counterexample-1", h.contradicting_evidence_refs)

    def test_gap_generates_target_hypothesis(self):
        g = EvidenceGap("g1", "yang_mills", "missing bridge", ("formal_statement",))
        h = self.build((g,)).hypotheses[-1]
        self.assertEqual(h.target_problem_id, "yang_mills")
        self.assertEqual(h.origin_kind, "EVIDENCE_GAP")

    def test_gap_only_campaign_covered(self):
        p = self.build((EvidenceGap("g1", "hodge_conjecture", "gap", ("candidate_artifact",)),))
        self.assertIn("hodge_conjecture", p.covered_problem_ids)

    def test_all_six_campaigns_are_reported(self):
        p = self.build()
        self.assertEqual(len(p.problem_counts), 6)

    def test_generated_hypotheses_are_proposed(self):
        self.assertTrue(all(h.state == "PROPOSED" for h in self.build().hypotheses))

    def test_no_proof_promotion(self):
        p = self.build()
        self.assertEqual(p.proof_validity, "NOT_VERIFIED")
        self.assertEqual(p.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(p.claim_state_mutated)

    def test_digest_validates(self):
        self.assertTrue(validate_discovery_portfolio(self.build()))

    def test_tampering_detected(self):
        p = self.build()
        bad = replace(p, evidence_gap_count=99)
        with self.assertRaises(ValueError):
            validate_discovery_portfolio(bad)

    def test_duplicate_gap_rejected(self):
        g = EvidenceGap("g1", "yang_mills", "gap", ("formal_statement",))
        with self.assertRaises(ValueError):
            self.build((g, g))

    def test_invalid_gap_problem_rejected(self):
        with self.assertRaises(ValueError):
            self.build((EvidenceGap("g1", "unknown", "gap", ("formal_statement",)),))

    def test_human_review_required(self):
        h = self.build().hypotheses[0]
        with self.assertRaises(ValueError):
            replace(h, human_review_required=False).validate()

    def test_confidence_is_ordinal_not_probability(self):
        h = self.build().hypotheses[0]
        self.assertEqual(h.confidence_semantics, "heuristic prioritization only; not probability")

    def test_invalid_confidence_rejected(self):
        h = self.build().hypotheses[0]
        with self.assertRaises(ValueError):
            replace(h, confidence_heuristic=9).validate()

    def test_hypothesis_requires_evidence_to_advance(self):
        h = self.build().hypotheses[0]
        with self.assertRaises(ValueError):
            advance_hypothesis(h, "UNDER_REVIEW", "")

    def test_hypothesis_advances_sequentially(self):
        h = advance_hypothesis(self.build().hypotheses[0], "UNDER_REVIEW", "review-1")
        self.assertEqual(h.state, "UNDER_REVIEW")

    def test_cannot_skip_review_state(self):
        with self.assertRaises(ValueError):
            advance_hypothesis(self.build().hypotheses[0], "SUPPORTED", "review-1")

    def test_terminal_state_cannot_advance(self):
        h = advance_hypothesis(self.build().hypotheses[0], "UNDER_REVIEW", "review-1")
        h = advance_hypothesis(h, "SUPPORTED", "review-2")
        with self.assertRaises(ValueError):
            advance_hypothesis(h, "REFUTED", "review-3")

    def test_no_result_does_not_generate_finding_hypothesis(self):
        p = build_validation_portfolio((), (self.transfer,))
        out = generate_hypotheses(self.ledger, p)
        self.assertEqual(out.hypotheses, ())

if __name__ == "__main__":
    unittest.main()
