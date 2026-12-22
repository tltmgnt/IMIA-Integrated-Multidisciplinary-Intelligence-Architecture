import unittest
from imia.proof_obligations import Obligation, State
from imia.proof_gap import analyze_gaps


def item(key, deps=()):
    return Obligation(key, "problem", "statement", "a" * 64, deps)


class GapTests(unittest.TestCase):
    def test_shared_dependency(self):
        items = [item("root", ("a", "b")), item("a", ("leaf",)),
                 item("b", ("leaf",)), item("leaf"), item("other")]
        report = analyze_gaps(items, "root")
        self.assertEqual([g.obligation for g in report.gaps], ["leaf", "a", "b", "root"])
        self.assertEqual(report.gaps[0].downstream, ("a", "b", "root"))
        self.assertEqual(report.gaps[-1].direct_dependencies, ("a", "b"))
        self.assertEqual(report.proof_validity, "NOT_ASSESSED")
        self.assertTrue(all(i.state == State.OPEN for i in items))

    def test_invalid_and_single(self):
        self.assertEqual(analyze_gaps([item("x")], "x").gaps[0].downstream, ())
        for items, root in [([], "x"), ([item("x", ("x",))], "x"),
                            ([item("x", ("missing",))], "x")]:
            with self.assertRaises(ValueError):
                analyze_gaps(items, root)
