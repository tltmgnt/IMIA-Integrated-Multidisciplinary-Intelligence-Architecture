import unittest
from dataclasses import replace
from imia.statement_correspondence import StatementStructure
from imia.semantic_review import SemanticReview, review_status, assess_review


class SemanticReviewTests(unittest.TestCase):
    def setUp(self):
        self.s = StatementStructure("P", (), (), ())
        self.r = SemanticReview("O1", self.s, self.s, "reviewer", "Checked scope", "ACCEPTED")

    def test_acceptance_is_not_proof(self):
        result = assess_review(self.r, "O1", self.s, self.s)
        self.assertEqual(result["semantic_status"], "ACCEPTED")
        self.assertEqual(result["proof_validity"], "NOT_ASSESSED")

    def test_changed_statement_or_obligation_is_stale(self):
        changed = replace(self.s, statement="Q")
        self.assertEqual(review_status(self.r, "O1", changed, self.s), "STALE")
        self.assertEqual(review_status(self.r, "O1", self.s, changed), "STALE")
        self.assertEqual(review_status(self.r, "O2", self.s, self.s), "STALE")

    def test_unresolved_cannot_be_accepted(self):
        with self.assertRaises(ValueError):
            replace(self.r, unresolved=("quantifier mismatch",))

    def test_inconclusive_retains_discrepancies(self):
        r = replace(self.r, decision="INCONCLUSIVE", unresolved=("scope",))
        self.assertEqual(review_status(r, "O1", self.s, self.s), "INCONCLUSIVE")

    def test_review_requires_justification(self):
        with self.assertRaises(ValueError):
            replace(self.r, justification=" ")
