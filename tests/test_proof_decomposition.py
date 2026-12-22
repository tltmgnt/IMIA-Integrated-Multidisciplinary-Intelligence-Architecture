import unittest
from imia.proof_decomposition import Decomposition as D, assess


class DecompositionTests(unittest.TestCase):
    def test_tree(self):
        a = assess("T", (D("T", ("A", "B"), ("H",)), D("A", ("C",))))
        self.assertEqual(a.reachable, ("A", "B", "C"))
        self.assertEqual(a.unresolved_assumptions, ("H",))
        self.assertEqual(a.implication, "NOT_VERIFIED")
        self.assertFalse(a.cycles)

    def test_cycle(self):
        a = assess("T", (D("T", ("A",)), D("A", ("T",))))
        self.assertEqual(a.cycles, (("T", "A", "T"),))
        self.assertEqual(a.implication, "NOT_VERIFIED")

    def test_assumptions_and_unrelated(self):
        a = assess("T", (D("T", ("A",), ("H",)), D("X", ("Y",), ("Z",))),
                   frozenset({"H"}))
        self.assertEqual(a.unresolved_assumptions, ())
        self.assertEqual(a.reachable, ("A",))

    def test_duplicate_parent(self):
        with self.assertRaises(ValueError):
            assess("T", (D("T", ("A",)), D("T", ("B",))))

    def test_self_cycle(self):
        self.assertEqual(assess("T", (D("T", ("T",)),)).cycles, (("T", "T"),))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            D("T", ("A", "A"))
        with self.assertRaises(ValueError):
            D("T", ())
