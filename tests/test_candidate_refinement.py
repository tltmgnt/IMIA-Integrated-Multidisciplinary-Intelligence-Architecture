import unittest

from imia.candidate_refinement import (
    RefinementFeedback, RefinementRegistry, register_candidate,
    refine_candidate, validate_registry,
)

SOURCE = "a" * 64


class CandidateRefinementTests(unittest.TestCase):
    def test_register_and_append_preserves_lineage(self):
        registry, original = register_candidate("P1", "  forall n, P n  ", SOURCE)
        updated, revised = refine_candidate(
            registry, original.revision_id, "forall n : Nat, P n",
            (RefinementFeedback("STRUCTURAL_GAP", "review://gap-1"),),
        )
        self.assertEqual(original.statement, "forall n, P n")
        self.assertEqual(revised.parent_revision_id, original.revision_id)
        self.assertEqual(revised.revision_number, 1)
        self.assertEqual(len(registry.revisions), 1)
        self.assertEqual(len(updated.revisions), 2)
        self.assertEqual(revised.status, "CANDIDATE_ONLY")
        self.assertEqual(revised.proof_validity, "NOT_VERIFIED")

    def test_multiple_revisions_form_immutable_chain(self):
        registry, first = register_candidate("P1", "P", SOURCE)
        registry, second = refine_candidate(
            registry, first.revision_id, "P and Q",
            (RefinementFeedback("INCONCLUSIVE", "run://17"),),
        )
        registry, third = refine_candidate(
            registry, second.revision_id, "P and Q and R",
            (RefinementFeedback("INDEPENDENT_SUPPORT", "review://22"),),
        )
        self.assertEqual(third.parent_revision_id, second.revision_id)
        self.assertEqual(third.revision_number, 2)
        self.assertEqual(len(registry.revisions), 3)
        validate_registry(registry)

    def test_rejects_missing_feedback_and_unknown_parent(self):
        registry, candidate = register_candidate("P1", "P", SOURCE)
        with self.assertRaises(ValueError):
            refine_candidate(registry, candidate.revision_id, "Q", ())
        with self.assertRaises(ValueError):
            refine_candidate(registry, "missing", "Q",
                             (RefinementFeedback("INCONCLUSIVE", "ref"),))

    def test_rejects_invalid_feedback_and_digest(self):
        registry, candidate = register_candidate("P1", "P", SOURCE)
        with self.assertRaises(ValueError):
            refine_candidate(registry, candidate.revision_id, "Q",
                             (RefinementFeedback("PROVED", "ref"),))
        with self.assertRaises(ValueError):
            register_candidate("P1", "P", "not-a-digest")

    def test_identical_revision_is_not_duplicated(self):
        registry, candidate = register_candidate("P1", "P", SOURCE)
        feedback = (RefinementFeedback("STRUCTURAL_GAP", "review://1"),)
        registry, _ = refine_candidate(registry, candidate.revision_id, "Q", feedback)
        with self.assertRaises(ValueError):
            refine_candidate(registry, candidate.revision_id, "Q", feedback)

    def test_registry_rejects_proof_promotion(self):
        registry, candidate = register_candidate("P1", "P", SOURCE)
        promoted = type(candidate)(
            candidate.revision_id, candidate.problem_id, candidate.parent_revision_id,
            candidate.statement, candidate.source_sha256, candidate.revision_number,
            candidate.feedback, "SUPPORTED", "VERIFIED",
        )
        with self.assertRaises(ValueError):
            validate_registry(RefinementRegistry((promoted,)))


if __name__ == "__main__":
    unittest.main()
