"""Synthetic tests for IMIA Milestone 220."""
from dataclasses import replace
import unittest

from imia.cross_problem_knowledge_transfer_219 import KnowledgeTransfer, advance_transfer
from imia.cross_problem_transfer_validation_220 import (
    TransferExperimentPlan, TransferExperimentResult, create_experiment_plan,
    start_experiment, record_experiment_result, record_independent_reproduction,
    close_experiment, build_validation_portfolio, validate_validation_portfolio,
)


def accepted_transfer():
    row = KnowledgeTransfer(
        transfer_id="xfer-220", source_problem_id="riemann_hypothesis",
        target_problem_id="p_vs_np", transfer_type="PROOF_TECHNIQUE",
        source_artifact_ref="artifact:source", source_revision="rev:1",
        rationale="Test whether a structural proof technique generalizes.",
        applicability_assumptions=("Invariant is preserved under target encoding.",),
        target_validation_plan="Compare against a fixed baseline.", created_at="2026-12-22",
    )
    for state, ref in (("MAPPED", "map:1"), ("TARGET_TESTED", "target:1"),
                       ("INDEPENDENTLY_REPRODUCED", "source-repro:1"),
                       ("ACCEPTED_FOR_REUSE", "adjudication:1")):
        row = advance_transfer(row, state, evidence_ref=ref)
    return row


def plan(**changes):
    values = dict(
        experiment_id="exp-220", transfer_id="xfer-220",
        target_problem_id="p_vs_np",
        hypothesis="The transferred technique improves proof-search efficiency.",
        protocol_ref="protocol:1", baseline_definition="Frozen baseline method v1",
        success_metric="normalized verified candidate yield",
        acceptance_threshold=0.1, control_strategy="same inputs and compute budget",
        preregistration_ref="prereg:1", created_at="2026-12-22",
    )
    values.update(changes)
    return TransferExperimentPlan(**values)


def running():
    return start_experiment(create_experiment_plan(accepted_transfer(), plan()))


class TransferValidationTests(unittest.TestCase):
    def test_plan_requires_accepted_transfer(self):
        row = KnowledgeTransfer(
            transfer_id="x", source_problem_id="riemann_hypothesis",
            target_problem_id="p_vs_np", transfer_type="PROOF_TECHNIQUE",
            source_artifact_ref="a", source_revision="r", rationale="why",
            applicability_assumptions=(), target_validation_plan="test", created_at="now")
        with self.assertRaises(ValueError):
            create_experiment_plan(row, plan(transfer_id="x"))

    def test_target_must_match_transfer(self):
        with self.assertRaises(ValueError):
            create_experiment_plan(accepted_transfer(), plan(target_problem_id="hodge_conjecture"))

    def test_threshold_range(self):
        with self.assertRaises(ValueError):
            create_experiment_plan(accepted_transfer(), plan(acceptance_threshold=1.5))

    def test_start_only_from_planned(self):
        rec = running()
        with self.assertRaises(ValueError):
            start_experiment(rec)

    def test_record_result_requires_running(self):
        rec = create_experiment_plan(accepted_transfer(), plan())
        result = TransferExperimentResult("exp-220", "IMPROVED", .8, .6, "result:1")
        with self.assertRaises(ValueError):
            record_experiment_result(rec, result)

    def test_positive_result_is_completed_not_accepted(self):
        rec = record_experiment_result(running(),
            TransferExperimentResult("exp-220", "IMPROVED", .8, .6, "result:1"))
        self.assertEqual(rec.state, "COMPLETED")

    def test_counterexample_requires_reference(self):
        with self.assertRaises(ValueError):
            TransferExperimentResult("exp-220", "COUNTEREXAMPLE_FOUND", 0, 0, "r").validate()

    def test_counterexample_is_preserved(self):
        rec = record_experiment_result(running(),
            TransferExperimentResult("exp-220", "COUNTEREXAMPLE_FOUND", .2, .5,
                                     "result:2", ("counterexample:abc",)))
        self.assertEqual(rec.result.counterexample_refs, ("counterexample:abc",))

    def test_inconclusive_is_explicit(self):
        rec = record_experiment_result(running(),
            TransferExperimentResult("exp-220", "INCONCLUSIVE", 0, 0, "result:3"))
        self.assertEqual(rec.state, "INCONCLUSIVE")

    def test_improvement_requires_independent_reproduction_to_close(self):
        rec = record_experiment_result(running(),
            TransferExperimentResult("exp-220", "IMPROVED", .8, .6, "result:1"))
        with self.assertRaises(ValueError):
            close_experiment(rec, "review:1")

    def test_independent_reproduction_is_separate(self):
        rec = record_experiment_result(running(),
            TransferExperimentResult("exp-220", "IMPROVED", .8, .6, "result:1"))
        reproduced = record_independent_reproduction(rec, "reproduction:1")
        self.assertEqual(reproduced.state, "INDEPENDENTLY_REPRODUCED")
        self.assertEqual(reproduced.result.independent_reproduction_ref, "reproduction:1")

    def test_close_after_reproduction(self):
        rec = record_experiment_result(running(),
            TransferExperimentResult("exp-220", "IMPROVED", .8, .6, "result:1"))
        rec = record_independent_reproduction(rec, "reproduction:1")
        closed = close_experiment(rec, "adjudication:2")
        self.assertEqual(closed.state, "CLOSED")

    def test_portfolio_reports_negative_results(self):
        rec = record_experiment_result(running(),
            TransferExperimentResult("exp-220", "REGRESSED", .2, .6, "result:4"))
        portfolio = build_validation_portfolio((rec,), (accepted_transfer(),))
        self.assertEqual(portfolio.regressed_or_counterexample_count, 1)
        self.assertTrue(validate_validation_portfolio(portfolio, (accepted_transfer(),)))

    def test_duplicate_experiment_rejected(self):
        rec = running()
        with self.assertRaises(ValueError):
            build_validation_portfolio((rec, rec), (accepted_transfer(),))

    def test_digest_tampering_detected(self):
        portfolio = build_validation_portfolio((), (accepted_transfer(),))
        with self.assertRaises(ValueError):
            validate_validation_portfolio(replace(portfolio, improved_count=1),
                                          (accepted_transfer(),))

    def test_proof_state_never_promoted(self):
        portfolio = build_validation_portfolio((), (accepted_transfer(),))
        self.assertEqual(portfolio.proof_validity, "NOT_VERIFIED")
        self.assertEqual(portfolio.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(portfolio.claim_state_mutated)


if __name__ == "__main__":
    unittest.main()
