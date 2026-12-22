"""Synthetic quality-gate tests for Milestone 222."""
import unittest
from dataclasses import replace
from imia.cross_problem_knowledge_transfer_219 import KnowledgeTransfer, advance_transfer, build_transfer_ledger
from imia.cross_problem_transfer_validation_220 import TransferExperimentPlan, TransferExperimentResult, create_experiment_plan, start_experiment, record_experiment_result, build_validation_portfolio
from imia.cross_problem_discovery_intelligence_221 import generate_hypotheses
from imia.discovery_quality_assurance_222 import HypothesisReview, evaluate_discovery_portfolio, validate_quality_portfolio

class DiscoveryQuality222Tests(unittest.TestCase):
    def setUp(self):
        t=KnowledgeTransfer("t1","riemann_hypothesis","p_vs_np","PROOF_TECHNIQUE","artifact","rev1","mapping",("assumption A",),"target plan","2026-12-22")
        t=advance_transfer(t,"MAPPED",evidence_ref="map")
        t=advance_transfer(t,"TARGET_TESTED",evidence_ref="target-test")
        t=advance_transfer(t,"INDEPENDENTLY_REPRODUCED",evidence_ref="repro")
        self.transfer=advance_transfer(t,"ACCEPTED_FOR_REUSE",evidence_ref="adjudication")
        ledger=build_transfer_ledger((self.transfer,))
        plan=TransferExperimentPlan("e1","t1","p_vs_np","candidate lemma","protocol","baseline","metric",0.2,"control","prereg","2026-12-22")
        record=start_experiment(create_experiment_plan(self.transfer,plan))
        result=TransferExperimentResult("e1","IMPROVED",0.5,0.2,"result-evidence",(),("bounded scope",))
        record=record_experiment_result(record,result)
        validation=build_validation_portfolio((record,),(self.transfer,))
        self.discovery=generate_hypotheses(ledger,validation)
        self.hypothesis=self.discovery.hypotheses[0]
    def review(self,**overrides):
        v=dict(hypothesis_id=self.hypothesis.hypothesis_id,source_portfolio_sha256=self.discovery.portfolio_sha256,
            reviewer_ref="human-reviewer-1",review_rationale="Reviewed definitions and scope.",novelty_status="DISTINCT_CANDIDATE",
            prior_artifact_refs=("prior-art-1",),comparison_method="statement and assumption comparison",mathematical_coherence=4,
            falsifiable=True,falsifiable_prediction="Under assumptions A, metric M changes by threshold T.",
            counterexample_search_protocol="Search boundary cases and adversarial constructions.",causal_status="SUPPORTED_RELATION",
            causal_evidence_refs=("causal-evidence-1",),temporal_phase="REVIEW_CYCLE_1",previous_phase="POST_REPORTED_RESULT",
            parent_review_digest="",decision="ACCEPT_FOR_TEST")
        v.update(overrides)
        return HypothesisReview(**v)
    def test_human_review_can_pass_gate(self):
        p=evaluate_discovery_portfolio(self.discovery,(self.review(),))
        self.assertEqual(p.accepted_for_test_ids,(self.hypothesis.hypothesis_id,))
    def test_unknown_novelty_cannot_pass(self):
        with self.assertRaises(ValueError): self.review(novelty_status="UNKNOWN",prior_artifact_refs=()).validate()
    def test_restatement_cannot_pass(self):
        with self.assertRaises(ValueError): self.review(novelty_status="RESTATEMENT").validate()
    def test_distinct_requires_prior_art(self):
        with self.assertRaises(ValueError): self.review(prior_artifact_refs=()).validate()
    def test_falsifiability_required(self):
        with self.assertRaises(ValueError): self.review(falsifiable=False).validate()
    def test_counterexample_protocol_required(self):
        with self.assertRaises(ValueError): self.review(counterexample_search_protocol="").validate()
    def test_coherence_threshold(self):
        with self.assertRaises(ValueError): self.review(mathematical_coherence=2).validate()
    def test_analogy_not_causal_support(self):
        with self.assertRaises(ValueError): self.review(causal_status="ANALOGY_ONLY").validate()
    def test_causal_refs_required(self):
        with self.assertRaises(ValueError): self.review(causal_evidence_refs=()).validate()
    def test_revise_decision(self):
        p=evaluate_discovery_portfolio(self.discovery,(self.review(decision="REVISE",novelty_status="UNKNOWN",prior_artifact_refs=()),))
        self.assertFalse(p.accepted_for_test_ids)
    def test_missing_review_pending(self):
        p=evaluate_discovery_portfolio(self.discovery,())
        self.assertEqual(p.pending_hypothesis_ids,(self.hypothesis.hypothesis_id,))
    def test_source_digest_binding(self):
        with self.assertRaises(ValueError): evaluate_discovery_portfolio(self.discovery,(self.review(source_portfolio_sha256="0"*64),))
    def test_unknown_hypothesis_rejected(self):
        with self.assertRaises(ValueError): evaluate_discovery_portfolio(self.discovery,(self.review(hypothesis_id="missing"),))
    def test_duplicate_reviews_rejected(self):
        with self.assertRaises(ValueError): evaluate_discovery_portfolio(self.discovery,(self.review(),self.review()))
    def test_deterministic_priority(self):
        a=evaluate_discovery_portfolio(self.discovery,(self.review(),))
        b=evaluate_discovery_portfolio(self.discovery,(self.review(),))
        self.assertEqual(a.directions,b.directions)
        self.assertEqual(a.portfolio_sha256,b.portfolio_sha256)
    def test_tamper_detected(self):
        p=evaluate_discovery_portfolio(self.discovery,(self.review(),))
        with self.assertRaises(ValueError): validate_quality_portfolio(replace(p,pending_hypothesis_ids=("tampered",)))
    def test_proof_state_unchanged(self):
        p=evaluate_discovery_portfolio(self.discovery,(self.review(),))
        self.assertEqual(p.proof_validity,"NOT_VERIFIED")
        self.assertEqual(p.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(p.claim_state_mutated)

if __name__=="__main__": unittest.main()
