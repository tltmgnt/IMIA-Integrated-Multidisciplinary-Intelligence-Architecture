"""Synthetic tests for the integrated TGA/research/Lean feedback controller."""
import unittest
from dataclasses import replace

from imia.topological_gap_solution_engine import (
    GapObligation, MathNode, MathematicalState, ResearchAction,
)
from imia.verification_evidence_ledger import VerificationEvidenceLedger
from imia.integrated_tga_research_lean_controller import (
    ResearchExecutionReceipt, run_research_feedback_cycle,
    validate_feedback_cycle,
)

H = "a" * 64
S = "b" * 64
A = "c" * 64
UTC = "2026-12-22T12:00:00Z"


def fixtures():
    current = MathematicalState("current", "RH", "RH-main", 1, H, (), ())
    target = MathematicalState("target", "RH", "RH-main", 1, H,
                               (MathNode("lemma-1", "LEMMA", "Key lemma", H),), ())
    gap_id = __import__("hashlib").sha256(
        __import__("json").dumps({"kind": "MISSING_NODE", "key": "lemma-1",
                                  "statement_sha256": H},
                                 sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()[:24]
    obligation = GapObligation("obl-1", gap_id, "RH", "RH-main", 1, H,
                               "MISSING_NODE", "Missing key lemma", "Develop lemma")
    action = ResearchAction("act-1", gap_id, "lemma research", .9, .8, .7, .2, 1.0, .1)
    return current, target, obligation, action, gap_id


def receipt(gap_id, **changes):
    fields = dict(
        receipt_id="receipt-1", action_id="act-1", problem_id="RH",
        statement_id="RH-main", statement_version=1, statement_sha256=H,
        gap_id=gap_id, obligation_id="obl-1", candidate_id="candidate-1",
        source_sha256=S, artifact_sha256=A, execution_status="OBSERVED",
        evidence_kind="EXPERIMENT", verification_method="bounded experiment",
        verifier_id="runner-1", provenance_ref="run://1",
        recorded_at_utc=UTC,
    )
    fields.update(changes)
    return ResearchExecutionReceipt(**fields)


class IntegratedControllerTests(unittest.TestCase):
    def test_gap_assessment_and_action_ranking(self):
        current, target, obligation, action, _ = fixtures()
        gaps, cycle, ledger = run_research_feedback_cycle(
            "cycle-1", current, target, (obligation,), (action,), (),
            VerificationEvidenceLedger())
        self.assertEqual(len(gaps.gaps), 1)
        self.assertEqual(cycle.ranked_action_ids, ("act-1",))
        self.assertEqual(len(ledger.records), 0)

    def test_exact_bound_receipt_appends_evidence(self):
        current, target, obligation, action, gap = fixtures()
        _, cycle, ledger = run_research_feedback_cycle(
            "cycle-1", current, target, (obligation,), (action,),
            (receipt(gap),), VerificationEvidenceLedger())
        self.assertEqual(len(ledger.records), 1)
        self.assertTrue(cycle.receipt_assessments[0].accepted_into_ledger)

    def test_verified_receipt_is_not_proof(self):
        current, target, obligation, action, gap = fixtures()
        _, cycle, ledger = run_research_feedback_cycle(
            "cycle-1", current, target, (obligation,), (action,),
            (receipt(gap, execution_status="VERIFIED",
                     verifier_report_sha256="d" * 64),),
            VerificationEvidenceLedger())
        self.assertEqual(cycle.verified_receipt_count, 1)
        self.assertEqual(cycle.proof_validity, "NOT_VERIFIED")
        self.assertEqual(cycle.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(cycle.claim_state_mutated)
        self.assertIn("REQUIRES_EXTERNAL_VALIDATION", cycle.receipt_assessments[0].disposition)

    def test_verified_receipt_requires_report_digest(self):
        current, target, obligation, action, gap = fixtures()
        _, cycle, ledger = run_research_feedback_cycle(
            "cycle-1", current, target, (obligation,), (action,),
            (receipt(gap, execution_status="VERIFIED"),),
            VerificationEvidenceLedger())
        self.assertFalse(cycle.receipt_assessments[0].accepted_into_ledger)
        self.assertEqual(len(ledger.records), 0)

    def test_wrong_action_rejected(self):
        current, target, obligation, action, gap = fixtures()
        _, cycle, ledger = run_research_feedback_cycle(
            "cycle-1", current, target, (obligation,), (action,),
            (receipt(gap, action_id="unknown"),), VerificationEvidenceLedger())
        self.assertEqual(cycle.rejected_receipt_count, 1)
        self.assertEqual(len(ledger.records), 0)

    def test_wrong_gap_binding_rejected(self):
        current, target, obligation, action, gap = fixtures()
        _, cycle, ledger = run_research_feedback_cycle(
            "cycle-1", current, target, (obligation,), (action,),
            (receipt(gap, gap_id="other-gap"),), VerificationEvidenceLedger())
        self.assertFalse(cycle.receipt_assessments[0].accepted_into_ledger)

    def test_wrong_obligation_rejected(self):
        current, target, obligation, action, gap = fixtures()
        _, cycle, ledger = run_research_feedback_cycle(
            "cycle-1", current, target, (obligation,), (action,),
            (receipt(gap, obligation_id="other"),), VerificationEvidenceLedger())
        self.assertFalse(cycle.receipt_assessments[0].accepted_into_ledger)

    def test_wrong_problem_rejected(self):
        current, target, obligation, action, gap = fixtures()
        _, cycle, ledger = run_research_feedback_cycle(
            "cycle-1", current, target, (obligation,), (action,),
            (receipt(gap, problem_id="BSD"),), VerificationEvidenceLedger())
        self.assertIn("THEOREM_BINDING_MISMATCH",
                      cycle.receipt_assessments[0].blockers)

    def test_wrong_statement_version_rejected(self):
        current, target, obligation, action, gap = fixtures()
        _, cycle, ledger = run_research_feedback_cycle(
            "cycle-1", current, target, (obligation,), (action,),
            (receipt(gap, statement_version=2),), VerificationEvidenceLedger())
        self.assertFalse(cycle.receipt_assessments[0].accepted_into_ledger)

    def test_wrong_statement_digest_rejected(self):
        current, target, obligation, action, gap = fixtures()
        _, cycle, ledger = run_research_feedback_cycle(
            "cycle-1", current, target, (obligation,), (action,),
            (receipt(gap, statement_sha256="e" * 64),), VerificationEvidenceLedger())
        self.assertFalse(cycle.receipt_assessments[0].accepted_into_ledger)

    def test_duplicate_receipt_ids_rejected(self):
        current, target, obligation, action, gap = fixtures()
        with self.assertRaisesRegex(ValueError, "duplicate receipt"):
            run_research_feedback_cycle("cycle-1", current, target, (obligation,),
                (action,), (receipt(gap), receipt(gap)), VerificationEvidenceLedger())

    def test_duplicate_cycle_evidence_rejected(self):
        current, target, obligation, action, gap = fixtures()
        ledger = VerificationEvidenceLedger()
        _, _, ledger = run_research_feedback_cycle("cycle-1", current, target,
            (obligation,), (action,), (receipt(gap),), ledger)
        _, cycle, updated = run_research_feedback_cycle("cycle-1", current, target,
            (obligation,), (action,), (receipt(gap),), ledger)
        self.assertFalse(cycle.receipt_assessments[0].accepted_into_ledger)
        self.assertEqual(len(updated.records), 1)

    def test_bad_receipt_digest_rejected(self):
        current, target, obligation, action, gap = fixtures()
        with self.assertRaises(ValueError):
            run_research_feedback_cycle("cycle-1", current, target, (obligation,),
                (action,), (receipt(gap, artifact_sha256="bad"),),
                VerificationEvidenceLedger())

    def test_receipt_requires_timestamp(self):
        current, target, obligation, action, gap = fixtures()
        with self.assertRaises(ValueError):
            run_research_feedback_cycle("cycle-1", current, target, (obligation,),
                (action,), (receipt(gap, recorded_at_utc=""),),
                VerificationEvidenceLedger())

    def test_rejected_execution_still_records_negative_evidence(self):
        current, target, obligation, action, gap = fixtures()
        _, cycle, ledger = run_research_feedback_cycle("cycle-1", current, target,
            (obligation,), (action,),
            (receipt(gap, execution_status="REJECTED"),), VerificationEvidenceLedger())
        self.assertEqual(len(ledger.records), 1)
        self.assertEqual(ledger.records[0].outcome, "REJECTED")

    def test_multiple_receipts_preserve_chain(self):
        current, target, obligation, action, gap = fixtures()
        r2 = receipt(gap, receipt_id="receipt-2", candidate_id="candidate-2")
        _, cycle, ledger = run_research_feedback_cycle("cycle-1", current, target,
            (obligation,), (action,), (receipt(gap), r2), VerificationEvidenceLedger())
        ledger.validate()
        self.assertEqual(len(ledger.records), 2)
        self.assertEqual(ledger.records[1].previous_record_sha256,
                         ledger.records[0].record_sha256)

    def test_cycle_digest_and_ledger_binding_validate(self):
        current, target, obligation, action, gap = fixtures()
        gaps, cycle, ledger = run_research_feedback_cycle("cycle-1", current, target,
            (obligation,), (action,), (receipt(gap),), VerificationEvidenceLedger())
        validate_feedback_cycle(cycle, gaps, VerificationEvidenceLedger(), ledger)

    def test_tampered_cycle_digest_rejected(self):
        current, target, obligation, action, gap = fixtures()
        gaps, cycle, ledger = run_research_feedback_cycle("cycle-1", current, target,
            (obligation,), (action,), (), VerificationEvidenceLedger())
        with self.assertRaisesRegex(ValueError, "digest"):
            validate_feedback_cycle(replace(cycle, decision="FORGED"), gaps,
                                    VerificationEvidenceLedger(), ledger)

    def test_ledger_before_mismatch_rejected(self):
        current, target, obligation, action, gap = fixtures()
        gaps, cycle, ledger = run_research_feedback_cycle("cycle-1", current, target,
            (obligation,), (action,), (), VerificationEvidenceLedger())
        forged = replace(cycle, ledger_before_sha256="f" * 64)
        with self.assertRaisesRegex(ValueError, "before binding"):
            validate_feedback_cycle(forged, gaps, VerificationEvidenceLedger(),
                                    VerificationEvidenceLedger())

    def test_proof_state_mutation_rejected(self):
        current, target, obligation, action, gap = fixtures()
        gaps, cycle, ledger = run_research_feedback_cycle("cycle-1", current, target,
            (obligation,), (action,), (), VerificationEvidenceLedger())
        with self.assertRaisesRegex(ValueError, "safeguards"):
            validate_feedback_cycle(replace(cycle, claim_state_mutated=True),
                                    gaps, VerificationEvidenceLedger(), ledger)

    def test_no_gap_routes_to_formal_verification(self):
        current, _, obligation, action, gap = fixtures()
        gaps, cycle, ledger = run_research_feedback_cycle("cycle-1", current,
            current, (), (), (), VerificationEvidenceLedger())
        self.assertEqual(cycle.decision,
                         "NO_DECLARED_STRUCTURAL_GAPS_REQUIRES_FORMAL_VERIFICATION")

    def test_cycle_preserves_claim_state(self):
        current, target, obligation, action, gap = fixtures()
        _, cycle, _ = run_research_feedback_cycle("cycle-1", current, target,
            (obligation,), (action,), (), VerificationEvidenceLedger())
        self.assertFalse(cycle.claim_state_mutated)


if __name__ == "__main__":
    unittest.main()
