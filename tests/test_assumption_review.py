import unittest
from dataclasses import replace
from imia.assumption_review import Assumption, assess_assumptions


class AssumptionTests(unittest.TestCase):
    def setUp(self):
        self.a = Assumption("a", "Base")
        self.b = Assumption("b", "Derived", ("a",), ("ref",), "reviewer", "ACCEPTED")

    def test_blocked_dependency(self):
        report = assess_assumptions([self.b, self.a], ["b"])
        self.assertFalse(report["all_required_reviewed"])
        self.assertEqual(report["assumptions"][1]["blocked_by"], ["a"])

    def test_reviewed_closure(self):
        a = replace(self.a, status="ACCEPTED", reviewer="r", evidence=("ref",))
        report = assess_assumptions([self.b, a], ["b"])
        self.assertTrue(report["all_required_reviewed"])
        self.assertEqual(report["proof_validity"], "NOT_ASSESSED")

    def test_invalid_records(self):
        for a in (replace(self.a, dependencies=("missing",)),
                  replace(self.a, dependencies=("b",)),
                  replace(self.a, status="ACCEPTED", reviewer="r"),
                  replace(self.a, status="REJECTED")):
            with self.assertRaises(ValueError):
                assess_assumptions([a, self.b], ["b"])

    def test_unknown_and_duplicate(self):
        with self.assertRaises(ValueError):
            assess_assumptions([self.a, self.a], ["a"])
        with self.assertRaises(ValueError):
            assess_assumptions([self.a], ["missing"])

    def test_unrelated_not_in_report(self):
        report = assess_assumptions([self.a, self.b], ["a"])
        self.assertEqual([r["id"] for r in report["assumptions"]], ["a"])
