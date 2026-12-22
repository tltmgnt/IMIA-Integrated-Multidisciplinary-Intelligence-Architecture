import unittest
from imia.proof_obligations import Obligation, State
from imia.investigation_priority import Estimate, rank_investigations


def item(key, deps=()):
    return Obligation(key, "p", "statement", "a" * 64, deps)


class PriorityTests(unittest.TestCase):
    def test_ranking_and_no_mutation(self):
        items = [item("root", ("a", "b")), item("a", ("leaf",)),
                 item("b", ("leaf",)), item("leaf")]
        report = rank_investigations(items, "root", {
            "leaf": Estimate(1, 2, 1), "a": Estimate(1, 1, 1),
            "b": Estimate(1, 1, 1)})
        self.assertEqual([p.obligation for p in report.ranked], ["leaf", "a", "b"])
        self.assertEqual(report.unestimated, ("root",))
        self.assertEqual(report.proof_validity, "NOT_ASSESSED")
        self.assertTrue(all(i.state == State.OPEN for i in items))

    def test_invalid(self):
        for args in [(float("nan"), 1, 1), (2, 1, 1), (1, -1, 1), (1, 1, -1)]:
            with self.assertRaises(ValueError):
                Estimate(*args)
        with self.assertRaises(ValueError):
            rank_investigations([item("x")], "x", {}, 0)
        with self.assertRaises(ValueError):
            rank_investigations([item("x"), item("y")], "x", {"y": Estimate(1, 1, 1)})

    def test_missing_estimates(self):
        report = rank_investigations([item("x")], "x", {})
        self.assertEqual(report.ranked, ())
        self.assertEqual(report.unestimated, ("x",))
