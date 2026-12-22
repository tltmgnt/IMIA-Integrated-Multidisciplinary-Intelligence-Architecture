import unittest
from imia.finite_lemma_check import check_finite


class FiniteLemmaTests(unittest.TestCase):
    def test_counterexample(self):
        r = check_finite([range(-2, 3)], lambda x: True, lambda x: x >= 0)
        self.assertEqual((r.status, r.counterexample), ("COUNTEREXAMPLE", (-2,)))

    def test_pass(self):
        r = check_finite([range(-2, 3)], lambda x: True, lambda x: x*x >= 0)
        self.assertEqual((r.status, r.checked, r.applicable), ("NO_COUNTEREXAMPLE", 5, 5))

    def test_vacuous(self):
        self.assertEqual(check_finite([[1]], lambda x: False, lambda x: False).status, "VACUOUS")

    def test_limit(self):
        self.assertEqual(check_finite([range(3)], lambda x: True, lambda x: True, limit=2).status, "INCONCLUSIVE_LIMIT")
        self.assertEqual(check_finite([range(2)], lambda x: True, lambda x: True, limit=2).status, "NO_COUNTEREXAMPLE")

    def test_empty_domain(self):
        self.assertEqual(check_finite([[]], lambda x: True, lambda x: True).status, "VACUOUS")

    def test_errors(self):
        with self.assertRaises(ValueError):
            check_finite([], lambda: True, lambda: True, limit=0)
        with self.assertRaises(ZeroDivisionError):
            check_finite([[0]], lambda x: True, lambda x: 1/x)
