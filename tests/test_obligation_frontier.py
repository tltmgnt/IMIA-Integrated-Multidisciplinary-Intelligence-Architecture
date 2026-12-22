import unittest
from imia.proof_obligations import Obligation, State
from imia.obligation_frontier import analyze_frontier


def item(key, deps=()):
    return Obligation(key, "problem", "statement", "a" * 64, deps)


class FrontierTests(unittest.TestCase):
    def test_diamond_and_unreachable(self):
        items = [item("root", ("a", "b")), item("a", ("leaf",)),
                 item("b", ("leaf",)), item("leaf"), item("other")]
        result = analyze_frontier(items, "root")
        self.assertEqual(result.layers, (("leaf",), ("a", "b"), ("root",)))
        self.assertEqual(result.critical_depth, 2)
        self.assertNotIn("other", result.reachable)
        self.assertEqual(result.proof_validity, "NOT_ASSESSED")
        self.assertTrue(all(x.state == State.OPEN for x in items))

    def test_single_and_invalid(self):
        self.assertEqual(analyze_frontier([item("x")], "x").layers, (("x",),))
        for items, root in [([], "x"), ([item("x", ("missing",))], "x"),
                            ([item("x", ("x",))], "x")]:
            with self.assertRaises(ValueError):
                analyze_frontier(items, root)
