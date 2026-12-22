"""Synthetic tests for IMIA Milestone 218; no scientific claims are tested."""
import unittest

from imia.scientific_gap_intake_216 import register_gap
from imia.universal_hypothesis_generation_218 import (
    HYPOTHESIS_WEIGHTS, calculate_hypothesis_priority, generate_hypothesis,
    rank_hypotheses, register_opportunity, validate_hypothesis_report,
)


def sample_gap(gap_id="gap_bio_01", domain="life_sciences", discipline="cell_biology"):
    return register_gap(
        gap_id=gap_id, domain_id=domain, discipline_id=discipline,
        title="Illustrative feedback question",
        gap_statement="The relationship between two measured feedback features is uncertain.",
        research_question="Does the proposed feedback mechanism predict a measurable response?",
        significance=4, uncertainty=4, evidence_gap=3, tractability=3, feasibility=4, urgency=2,
        evidence_quality="LOW", evidence_refs=("source_record_01",),
        assumptions=("measurement_is_valid",), blockers=("expert_review_pending",),
    )


def sample_opportunity(gaps=None):
    gaps = gaps or (sample_gap(),)
    return register_opportunity(
        opportunity_id="opportunity_feedback_01", gaps=gaps,
        proposed_mechanism="a delayed negative-feedback mechanism",
        assumptions=("system_is_stationary_during_measurement",),
        predicted_observations=("response_amplitude_decreases_as_delay_is_reduced",),
        rejection_conditions=("response_amplitude_does_not_change_across_preregistered_delay_levels",),
        proposed_experiment="Compare preregistered response measurements across controlled delay levels.",
        evidence_deficiencies=("independent_measurement_replication_missing",),
        failed_research_refs=("failed_run_01",),
        inconclusive_research_refs=("inconclusive_run_02",),
        counterexample_refs=("counterexample_search_01",),
        competing_explanations=("measurement_artifact", "unmodeled_external_input"),
        scores=dict(significance=4, falsifiability=5, evidence_readiness=2,
                    cross_domain_leverage=3, tractability=4, uncertainty_reduction=4),
    )


class TestHypothesisGeneration218(unittest.TestCase):
    def setUp(self):
        self.gap = sample_gap()
        self.opportunity = sample_opportunity((self.gap,))
        self.hypothesis = generate_hypothesis(
            self.opportunity, gaps=(self.gap,), hypothesis_id="hypothesis_feedback_01"
        )

    def test_01_score_zero(self):
        self.assertEqual(calculate_hypothesis_priority({k: 0 for k in HYPOTHESIS_WEIGHTS}), 0)

    def test_02_score_maximum(self):
        self.assertEqual(calculate_hypothesis_priority({k: 5 for k in HYPOTHESIS_WEIGHTS}), 100)

    def test_03_score_rejects_missing_dimension(self):
        with self.assertRaises(ValueError):
            calculate_hypothesis_priority({"significance": 5})

    def test_04_score_rejects_out_of_range(self):
        scores = {k: 3 for k in HYPOTHESIS_WEIGHTS}
        scores["falsifiability"] = 6
        with self.assertRaises(ValueError):
            calculate_hypothesis_priority(scores)

    def test_05_score_rejects_boolean(self):
        scores = {k: 3 for k in HYPOTHESIS_WEIGHTS}
        scores["significance"] = True
        with self.assertRaises(ValueError):
            calculate_hypothesis_priority(scores)

    def test_06_hypothesis_is_candidate(self):
        self.assertEqual(self.hypothesis.state, "CANDIDATE")

    def test_07_human_review_required(self):
        self.assertTrue(self.hypothesis.human_review_required)

    def test_08_preregistration_required(self):
        self.assertTrue(self.hypothesis.preregistration_required)

    def test_09_no_experiment_claimed(self):
        self.assertFalse(self.hypothesis.experiment_executed)

    def test_10_no_discovery_claimed(self):
        self.assertFalse(self.hypothesis.scientific_finding_claimed)

    def test_11_proof_not_verified(self):
        self.assertEqual(self.hypothesis.proof_validity, "NOT_VERIFIED")

    def test_12_rejection_conditions_preserved(self):
        self.assertTrue(self.hypothesis.rejection_conditions)

    def test_13_competing_explanations_preserved(self):
        self.assertEqual(len(self.hypothesis.competing_explanations), 2)

    def test_14_failed_and_inconclusive_refs_preserved(self):
        self.assertTrue(self.hypothesis.failed_research_refs)
        self.assertTrue(self.hypothesis.inconclusive_research_refs)

    def test_15_counterexample_refs_preserved(self):
        self.assertTrue(self.hypothesis.counterexample_refs)

    def test_16_report_round_trip_validation(self):
        report = rank_hypotheses((self.hypothesis,))
        self.assertTrue(validate_hypothesis_report(report))

    def test_17_tampered_report_rejected(self):
        report = rank_hypotheses((self.hypothesis,))
        report["ranking"][0]["priority_score"] = 0
        with self.assertRaises(ValueError):
            validate_hypothesis_report(report)

    def test_18_duplicate_hypothesis_ids_rejected(self):
        with self.assertRaises(ValueError):
            rank_hypotheses((self.hypothesis, self.hypothesis))

    def test_19_missing_competing_explanation_rejected(self):
        with self.assertRaises(ValueError):
            register_opportunity(
                opportunity_id="opportunity_missing_alternatives", gaps=(self.gap,),
                proposed_mechanism="mechanism", assumptions=("assumption",),
                predicted_observations=("prediction",), rejection_conditions=("rejection",),
                proposed_experiment="experiment", competing_explanations=(),
                scores=dict(significance=1, falsifiability=1, evidence_readiness=1,
                            cross_domain_leverage=1, tractability=1, uncertainty_reduction=1),
            )

    def test_20_candidate_digest_tampering_rejected(self):
        from dataclasses import replace
        altered = replace(self.hypothesis, hypothesis_statement="tampered")
        with self.assertRaises(ValueError):
            altered.validate()


if __name__ == "__main__":
    unittest.main()
