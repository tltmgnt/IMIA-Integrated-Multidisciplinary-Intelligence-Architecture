"""Synthetic tests for IMIA Milestone 219."""
from dataclasses import replace
import unittest

from imia.cross_problem_knowledge_transfer_219 import (
    KnowledgeTransfer, advance_transfer, register_transfer, build_transfer_ledger,
    validate_transfer_ledger,
)


def proposal(**changes):
    fields = dict(
        transfer_id="xfer-001",
        source_problem_id="riemann_hypothesis",
        target_problem_id="p_vs_np",
        transfer_type="PROOF_TECHNIQUE",
        source_artifact_ref="artifact:sha256:source",
        source_revision="git:abc123",
        rationale="A shared structural reduction may be useful.",
        applicability_assumptions=("The target encoding preserves the relevant invariant.",),
        target_validation_plan="Formalize the mapping and run target-specific counterexample tests.",
        created_at="2026-12-22T00:00:00Z",
    )
    fields.update(changes)
    return KnowledgeTransfer(**fields)


class CrossProblemTransferTests(unittest.TestCase):
    def test_valid_proposal_registers(self):
        self.assertEqual(len(register_transfer((), proposal())), 1)

    def test_same_problem_rejected(self):
        with self.assertRaises(ValueError):
            proposal(target_problem_id="riemann_hypothesis").validate()

    def test_unknown_problem_rejected(self):
        with self.assertRaises(ValueError):
            proposal(source_problem_id="unknown").validate()

    def test_unknown_transfer_type_rejected(self):
        with self.assertRaises(ValueError):
            proposal(transfer_type="THEOREM_TRUTH").validate()

    def test_empty_assumption_rejected(self):
        with self.assertRaises(ValueError):
            proposal(applicability_assumptions=("",)).validate()

    def test_duplicate_transfer_id_rejected(self):
        with self.assertRaises(ValueError):
            register_transfer((proposal(),), proposal())

    def test_state_cannot_skip_mapping(self):
        with self.assertRaises(ValueError):
            advance_transfer(proposal(), "TARGET_TESTED", evidence_ref="test:1")

    def test_mapping_requires_reference(self):
        with self.assertRaises(ValueError):
            advance_transfer(proposal(), "MAPPED")

    def test_sequential_evidence_gates(self):
        row = advance_transfer(proposal(), "MAPPED", evidence_ref="map:1")
        row = advance_transfer(row, "TARGET_TESTED", evidence_ref="test:1")
        row = advance_transfer(row, "INDEPENDENTLY_REPRODUCED", evidence_ref="repro:1")
        self.assertEqual(row.state, "INDEPENDENTLY_REPRODUCED")

    def test_acceptance_requires_adjudication(self):
        row = advance_transfer(proposal(), "MAPPED", evidence_ref="map:1")
        row = advance_transfer(row, "TARGET_TESTED", evidence_ref="test:1")
        row = advance_transfer(row, "INDEPENDENTLY_REPRODUCED", evidence_ref="repro:1")
        with self.assertRaises(ValueError):
            advance_transfer(row, "ACCEPTED_FOR_REUSE")

    def test_acceptance_is_method_reuse_only(self):
        row = proposal()
        for state, ref in (("MAPPED", "map:1"), ("TARGET_TESTED", "test:1"),
                           ("INDEPENDENTLY_REPRODUCED", "repro:1"),
                           ("ACCEPTED_FOR_REUSE", "review:1")):
            row = advance_transfer(row, state, evidence_ref=ref)
        self.assertEqual(row.state, "ACCEPTED_FOR_REUSE")
        self.assertEqual(row.target_problem_id, "p_vs_np")

    def test_terminal_state_cannot_advance(self):
        row = advance_transfer(proposal(), "BLOCKED")
        with self.assertRaises(ValueError):
            advance_transfer(row, "MAPPED", evidence_ref="map:1")

    def test_rejection_requires_reason(self):
        with self.assertRaises(ValueError):
            advance_transfer(proposal(), "REJECTED")

    def test_ledger_matrix_and_missing_campaigns(self):
        ledger = build_transfer_ledger((proposal(),))
        self.assertIn(("riemann_hypothesis", "p_vs_np", 1), ledger.pair_counts)
        self.assertEqual(len(ledger.missing_problem_ids), 4)
        self.assertTrue(validate_transfer_ledger(ledger))

    def test_duplicate_ids_in_ledger_rejected(self):
        with self.assertRaises(ValueError):
            build_transfer_ledger((proposal(), proposal()))

    def test_digest_tampering_detected(self):
        ledger = build_transfer_ledger((proposal(),))
        with self.assertRaises(ValueError):
            validate_transfer_ledger(replace(ledger, missing_problem_ids=()))

    def test_proof_state_invariant(self):
        ledger = build_transfer_ledger((proposal(),))
        self.assertEqual(ledger.proof_validity, "NOT_VERIFIED")
        self.assertEqual(ledger.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(ledger.claim_state_mutated)


if __name__ == "__main__":
    unittest.main()
