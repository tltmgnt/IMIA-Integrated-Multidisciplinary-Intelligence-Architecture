"""Synthetic tests for IMIA Milestone 219; no experiment is executed."""
import unittest
from dataclasses import replace

from imia.scientific_gap_intake_216 import register_gap
from imia.universal_hypothesis_generation_218 import generate_hypothesis, register_opportunity
from imia.experiment_design_control_219 import (
    ReviewReceipt, assess_protocol, create_protocol, evaluate_execution_gate,
    record_preregistration, validate_execution_gate,
)


def fixture():
    gap = register_gap(
        gap_id="gap_bio_219", domain_id="life_sciences", discipline_id="cell_biology",
        title="Illustrative feedback question", gap_statement="A feedback response remains uncertain.",
        research_question="Does a delayed feedback mechanism predict a measurable response?",
        significance=4, uncertainty=4, evidence_gap=3, tractability=3, feasibility=4, urgency=2,
        evidence_quality="LOW", evidence_refs=("source_219",), assumptions=("measurement_valid",),
        blockers=("expert_review_pending",),
    )
    opportunity = register_opportunity(
        opportunity_id="opportunity_219", gaps=(gap,),
        proposed_mechanism="a delayed negative feedback mechanism",
        assumptions=("system_stationary",),
        predicted_observations=("response_amplitude_changes_with_delay",),
        rejection_conditions=("response_is_invariant_across_delay_levels",),
        proposed_experiment="Measure response across preregistered delay levels.",
        competing_explanations=("measurement_artifact", "external_input"),
        scores=dict(significance=4, falsifiability=5, evidence_readiness=2,
                    cross_domain_leverage=3, tractability=4, uncertainty_reduction=4),
    )
    hypothesis = generate_hypothesis(opportunity, gaps=(gap,), hypothesis_id="hypothesis_219")
    protocol = create_protocol(
        hypothesis, protocol_id="protocol_219", research_design="Randomized controlled laboratory study.",
        independent_variables=("feedback_delay_ms",), dependent_variables=("response_amplitude",),
        control_conditions=("zero_delay_control",), measurement_methods=("calibrated_sensor",),
        units_and_operational_definitions=("delay: milliseconds; amplitude: volts",),
        sample_size_and_power_rationale="Prospective power analysis with declared effect size and alpha.",
        statistical_analysis_plan="Predeclared regression model with confidence intervals.",
        randomization_and_blinding="Randomize allocation; blind outcome assessor.",
        inclusion_and_exclusion_criteria=("calibrated_sensor_passes_quality_check",),
        missing_data_and_exclusion_policy="Report missingness and apply prespecified handling.",
        stopping_rule="Stop at prespecified sample size or safety threshold.",
        safety_and_ethics_considerations="Bench-top non-human study; confirm institutional determination.",
        data_and_code_management_plan="Versioned raw data, analysis code, and environment manifest.",
        independent_replication_plan="Independent laboratory repeats the locked protocol.",
    )
    reviews = (
        ReviewReceipt("reviewer_domain", "org_alpha", "DOMAIN_EXPERT", "APPROVE", "rationale_domain", protocol.protocol_sha256),
        ReviewReceipt("reviewer_methods", "org_beta", "METHODS_REVIEWER", "APPROVE", "rationale_methods", protocol.protocol_sha256),
        ReviewReceipt("reviewer_stats", "org_gamma", "STATISTICIAN", "APPROVE", "rationale_stats", protocol.protocol_sha256),
    )
    return hypothesis, protocol, reviews


class TestExperimentDesignControl219(unittest.TestCase):
    def setUp(self):
        self.hypothesis, self.protocol, self.reviews = fixture()

    def test_01_protocol_binds_hypothesis_digest(self):
        self.assertEqual(self.protocol.hypothesis_sha256, self.hypothesis.hypothesis_sha256)

    def test_02_prediction_inherited(self):
        self.assertEqual(self.protocol.predicted_observations, self.hypothesis.predicted_observations)

    def test_03_rejection_condition_inherited(self):
        self.assertEqual(self.protocol.rejection_conditions, self.hypothesis.rejection_conditions)

    def test_04_competing_explanations_inherited(self):
        self.assertEqual(self.protocol.competing_explanations, self.hypothesis.competing_explanations)

    def test_05_digest_tampering_rejected(self):
        with self.assertRaises(ValueError):
            replace(self.protocol, research_design="tampered").validate(self.hypothesis)

    def test_06_missing_control_rejected(self):
        with self.assertRaises(ValueError):
            replace(self.protocol, control_conditions=()).validate(self.hypothesis)

    def test_07_missing_variables_rejected(self):
        with self.assertRaises(ValueError):
            replace(self.protocol, dependent_variables=()).validate(self.hypothesis)

    def test_08_review_receipt_digest_mismatch_rejected(self):
        bad = replace(self.reviews[0], protocol_sha256="0" * 64)
        with self.assertRaises(ValueError):
            assess_protocol(self.protocol, self.hypothesis, (bad,))

    def test_09_review_requires_all_roles(self):
        report = assess_protocol(self.protocol, self.hypothesis, self.reviews[:2], ethics_state="NOT_REQUIRED")
        self.assertEqual(report["state"], "REVIEW_REQUIRED")

    def test_10_review_requires_multiple_organizations(self):
        same_org = tuple(replace(r, organization_id="org_alpha") for r in self.reviews)
        report = assess_protocol(self.protocol, self.hypothesis, same_org, ethics_state="NOT_REQUIRED")
        self.assertEqual(report["state"], "REVIEW_REQUIRED")

    def test_11_approved_reviews_and_ethics_not_required(self):
        report = assess_protocol(self.protocol, self.hypothesis, self.reviews, ethics_state="NOT_REQUIRED")
        self.assertEqual(report["state"], "APPROVED_FOR_PREREGISTRATION")

    def test_12_ethics_pending_blocks(self):
        report = assess_protocol(self.protocol, self.hypothesis, self.reviews, ethics_state="PENDING")
        self.assertEqual(report["state"], "REVIEW_REQUIRED")

    def test_13_ethics_rejected_blocks(self):
        report = assess_protocol(self.protocol, self.hypothesis, self.reviews, ethics_state="REJECTED")
        self.assertEqual(report["state"], "REJECTED")

    def test_14_revise_decision_blocks(self):
        revised = (replace(self.reviews[0], decision="REVISE"), *self.reviews[1:])
        report = assess_protocol(self.protocol, self.hypothesis, revised, ethics_state="NOT_REQUIRED")
        self.assertEqual(report["state"], "REVIEW_REQUIRED")

    def test_15_preregistration_requires_approval(self):
        report = assess_protocol(self.protocol, self.hypothesis, (), ethics_state="NOT_REQUIRED")
        with self.assertRaises(ValueError):
            record_preregistration(self.protocol, self.hypothesis, report,
                registry_name="Registry", registry_record_id="record-219",
                registered_at_utc="2026-12-22T12:00:00Z",
                immutable_record_uri="https://example.org/record-219", registration_receipt_ref="receipt-219")

    def test_16_registration_record_binds_protocol(self):
        report = assess_protocol(self.protocol, self.hypothesis, self.reviews, ethics_state="NOT_REQUIRED")
        record = record_preregistration(self.protocol, self.hypothesis, report,
            registry_name="Example Registry", registry_record_id="record-219",
            registered_at_utc="2026-12-22T12:00:00Z",
            immutable_record_uri="https://example.org/record-219", registration_receipt_ref="receipt-219")
        self.assertEqual(record.protocol_sha256, self.protocol.protocol_sha256)

    def test_17_execution_gate_requires_registration(self):
        report = assess_protocol(self.protocol, self.hypothesis, self.reviews, ethics_state="NOT_REQUIRED")
        record = record_preregistration(self.protocol, self.hypothesis, report,
            registry_name="Example Registry", registry_record_id="record-219",
            registered_at_utc="2026-12-22T12:00:00Z",
            immutable_record_uri="https://example.org/record-219", registration_receipt_ref="receipt-219")
        gate = evaluate_execution_gate(self.protocol, self.hypothesis, report, record)
        self.assertTrue(gate["execution_authorized"])
        self.assertFalse(gate["execution_performed"])

    def test_18_execution_gate_integrity(self):
        report = assess_protocol(self.protocol, self.hypothesis, self.reviews, ethics_state="NOT_REQUIRED")
        record = record_preregistration(self.protocol, self.hypothesis, report,
            registry_name="Example Registry", registry_record_id="record-219",
            registered_at_utc="2026-12-22T12:00:00Z",
            immutable_record_uri="https://example.org/record-219", registration_receipt_ref="receipt-219")
        gate = evaluate_execution_gate(self.protocol, self.hypothesis, report, record)
        self.assertTrue(validate_execution_gate(gate))

    def test_19_execution_not_performed(self):
        report = assess_protocol(self.protocol, self.hypothesis, self.reviews, ethics_state="NOT_REQUIRED")
        record = record_preregistration(self.protocol, self.hypothesis, report,
            registry_name="Example Registry", registry_record_id="record-219",
            registered_at_utc="2026-12-22T12:00:00Z",
            immutable_record_uri="https://example.org/record-219", registration_receipt_ref="receipt-219")
        gate = evaluate_execution_gate(self.protocol, self.hypothesis, report, record)
        self.assertFalse(gate["execution_performed"])

    def test_20_execution_claim_injection_rejected(self):
        report = {"execution_performed": True, "scientific_findings_claimed": False,
                  "proof_validity": "NOT_VERIFIED", "execution_authorized": True,
                  "state": "READY_FOR_EXECUTION", "external_registry_authenticity": "NOT_VERIFIED"}
        with self.assertRaises(ValueError):
            validate_execution_gate(report)


if __name__ == "__main__":
    unittest.main()
