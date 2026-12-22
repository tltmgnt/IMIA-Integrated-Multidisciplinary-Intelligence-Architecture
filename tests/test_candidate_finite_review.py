import unittest
from imia.lemma_review import Review
from imia.candidate_finite_review import review_candidate


class CandidateFiniteReviewTests(unittest.TestCase):
    def setUp(self):
        self.c = Review("lemma-1", "problem-1", "Every integer is positive", "root")

    def test_witness_and_no_status_promotion(self):
        r = review_candidate(self.c, expected_id="lemma-1", domains=[range(-1, 2)],
                             hypothesis=lambda x: True, conclusion=lambda x: x > 0)
        self.assertEqual(r["finite_check"]["counterexample"], (-1,))
        self.assertEqual(r["finite_check"]["status"], "COUNTEREXAMPLE")
        self.assertEqual(r["review_status"], "PROPOSED")
        self.assertEqual(r["proof_validity"], "NOT_ASSESSED")

    def test_mismatch(self):
        with self.assertRaises(ValueError):
            review_candidate(self.c, expected_id="other", domains=[],
                             hypothesis=lambda: True, conclusion=lambda: True)

    def test_pass_is_not_proof(self):
        r = review_candidate(self.c, expected_id="lemma-1", domains=[[1, 2]],
                             hypothesis=lambda x: True, conclusion=lambda x: x > 0)
        self.assertEqual(r["finite_check"]["status"], "NO_COUNTEREXAMPLE")
        self.assertEqual(r["proof_validity"], "NOT_ASSESSED")

    def test_limit_and_vacuity(self):
        for h, limit, expected in [(lambda x: True, 1, "INCONCLUSIVE_LIMIT"),
                                    (lambda x: False, 3, "VACUOUS")]:
            r = review_candidate(self.c, expected_id="lemma-1", domains=[[1, 2]],
                                 hypothesis=h, conclusion=lambda x: True, limit=limit)
            self.assertEqual(r["finite_check"]["status"], expected)
