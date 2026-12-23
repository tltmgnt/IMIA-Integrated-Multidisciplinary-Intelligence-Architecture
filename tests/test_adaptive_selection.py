import unittest
from imia.adaptive_selection import Proposal, select


class SelectionTests(unittest.TestCase):
    def test_ranking_and_budget(self):
        a = Proposal("a", 2, 8, 0.5)
        b = Proposal("b", 1, 3, 1)
        c = Proposal("c", 5, 100, 1)
        self.assertEqual(select([a, b, c], 2), [b, a])

    def test_tie_break(self):
        a = Proposal("a", 1, 1, 1)
        b = Proposal("b", 1, 1, 1)
        self.assertEqual(select([b, a], 1), [a, b])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            select([Proposal("a", 0, 1, 1)], 1)
        with self.assertRaises(ValueError):
            select([Proposal("a", 1, float("nan"), 1)], 1)
        with self.assertRaises(ValueError):
            select([Proposal("a", 1, 1, 1)] * 2, 1)

    def test_empty_budget(self):
        self.assertEqual(select([Proposal("a", 1, 1, 1)], 0), [])


if __name__ == "__main__":
    unittest.main()
