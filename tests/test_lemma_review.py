import unittest
from imia.lemma_review import Review, validate_reviews


class TestLemmaReview(unittest.TestCase):
    def setUp(self):
        self.nodes = {"p": {"n"}}
        self.review = Review("c", "p", "Example statement", "n")

    def test_proposed(self):
        validate_reviews([self.review], self.nodes)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            validate_reviews([self.review, self.review], self.nodes)

    def test_unknown_node(self):
        with self.assertRaises(ValueError):
            validate_reviews([Review("c", "p", "statement", "missing")], self.nodes)

    def test_no_proof_claim(self):
        with self.assertRaises(ValueError):
            validate_reviews([Review("c", "p", "statement", "n", "PROVED")], self.nodes)

    def test_rejection_requires_reference(self):
        with self.assertRaises(ValueError):
            validate_reviews([Review("c", "p", "statement", "n", "REJECTED")], self.nodes)
        validate_reviews([Review("c", "p", "statement", "n", "REJECTED",
                                 counterexamples=("review:example",))], self.nodes)

    def test_unknown_problem(self):
        with self.assertRaises(ValueError):
            validate_reviews([Review("c", "other", "statement", "n")], self.nodes)
