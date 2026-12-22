"""Synthetic tests for integrated mathematical discovery evaluation."""
import unittest

from imia.integrated_mathematical_discovery import (
    REQUIRED_COMPONENTS, DiscoveryBinding, assess_mathematical_discovery,
    create_component_snapshot, validate_discovery_evaluation,
)

H = "a" * 64
B = "b" * 64
C = "c" * 64
D = "d" * 64


def binding():
    return DiscoveryBinding("riemann_hypothesis", "claim-1", "candidate-1",
                            "statement-1", 1, H, B)


def snapshots(b=None, states=None, outcomes=None, blockers=None):
    b = b or binding()
    states = states or {}
    outcomes = outcomes or {}
    blockers = blockers or {}
    return tuple(create_component_snapshot(
        component=name, state=states.get(name, "COMPLETE"),
        outcome=outcomes.get(name, "RECORDED"),
        binding=b, component_record_sha256=C, evidence_sha256=D,
        blockers=blockers.get(name, ())) for name in REQUIRED_COMPONENTS)


class IntegratedDiscoveryTests(unittest.TestCase):
    def test_all_components_ready_for_human_review(self):
        report = assess_mathematical_discovery("eval-1", binding(), snapshots())
        self.assertEqual(report.decision, "READY_FOR_FINAL_HUMAN_REVIEW")
        self.assertEqual(report.component_coverage, 1.0)
        self.assertEqual(report.workflow_completion, 1.0)
        validate_discovery_evaluation(report)

    def test_missing_component_blocks(self):
        report = assess_mathematical_discovery("eval-1", binding(), snapshots()[:-1])
        self.assertIn("FORMAL_PROOF_REVIEW", report.missing_components)
        self.assertEqual(report.decision, "INCOMPLETE_OR_BLOCKED")

    def test_partial_component_blocks(self):
        name = REQUIRED_COMPONENTS[0]
        report = assess_mathematical_discovery("eval-1", binding(),
            snapshots(states={name: "PARTIAL"}))
        self.assertIn(name, report.incomplete_components)

    def test_blocked_component_blocks(self):
        name = REQUIRED_COMPONENTS[1]
        report = assess_mathematical_discovery("eval-1", binding(),
            snapshots(states={name: "BLOCKED"}))
        self.assertIn(name, report.incomplete_components)

    def test_failed_component_blocks(self):
        name = REQUIRED_COMPONENTS[2]
        report = assess_mathematical_discovery("eval-1", binding(),
            snapshots(states={name: "FAILED"}))
        self.assertIn(name, report.incomplete_components)

    def test_inconclusive_component_blocks(self):
        name = REQUIRED_COMPONENTS[3]
        report = assess_mathematical_discovery("eval-1", binding(),
            snapshots(states={name: "INCONCLUSIVE"}))
        self.assertIn(name, report.incomplete_components)

    def test_adverse_reproducibility_outcome_blocks(self):
        report = assess_mathematical_discovery("eval-1", binding(),
            snapshots(outcomes={"REPRODUCIBILITY": "DIVERGENT"}))
        self.assertIn("REPRODUCIBILITY", report.adverse_components)

    def test_contradictory_external_validation_blocks(self):
        report = assess_mathematical_discovery("eval-1", binding(),
            snapshots(outcomes={"EXTERNAL_VALIDATION": "CONTRADICTS"}))
        self.assertIn("EXTERNAL_VALIDATION", report.adverse_components)

    def test_stale_statement_binding_blocks(self):
        b = binding()
        items = list(snapshots(b))
        stale_binding = DiscoveryBinding(b.problem_id, b.claim_id, b.candidate_id,
                                         b.statement_id, 2, C, B)
        items[0] = create_component_snapshot(
            component=REQUIRED_COMPONENTS[0], state="COMPLETE", outcome="RECORDED",
            binding=stale_binding, component_record_sha256=C, evidence_sha256=D)
        report = assess_mathematical_discovery("eval-1", b, items)
        self.assertIn(REQUIRED_COMPONENTS[0], report.stale_components)

    def test_duplicate_component_rejected(self):
        items = snapshots()
        with self.assertRaises(ValueError):
            assess_mathematical_discovery("eval-1", binding(), items + (items[0],))

    def test_component_digest_tampering_rejected(self):
        item = snapshots()[0]
        object.__setattr__(item, "outcome", "CONTRADICTS")
        with self.assertRaises(ValueError):
            assess_mathematical_discovery("eval-1", binding(), (item,))

    def test_explicit_blocker_propagates(self):
        name = REQUIRED_COMPONENTS[4]
        report = assess_mathematical_discovery("eval-1", binding(),
            snapshots(blockers={name: ("review evidence missing",)}))
        self.assertTrue(any(name + ":review evidence missing" == x for x in report.blockers))

    def test_proof_state_never_promoted(self):
        report = assess_mathematical_discovery("eval-1", binding(), snapshots())
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)

    def test_report_digest_tampering_rejected(self):
        report = assess_mathematical_discovery("eval-1", binding(), snapshots())
        object.__setattr__(report, "workflow_completion", 0.5)
        with self.assertRaises(ValueError):
            validate_discovery_evaluation(report)


if __name__ == "__main__":
    unittest.main()
