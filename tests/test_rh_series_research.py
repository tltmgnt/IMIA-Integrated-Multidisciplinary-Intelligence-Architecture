import unittest
from fractions import Fraction
from imia.rh_series_research import series_bound, research_report


class SeriesResearchTests(unittest.TestCase):
    def test_bounds(self):
        for k in (2, 3, 4):
            for n in (1, 5, 10):
                r = series_bound(k, n)
                lo, hi = Fraction(r["lower"]), Fraction(r["upper"])
                self.assertLess(lo, hi)
                self.assertEqual(hi - lo, Fraction(r["width"]))
                nxt = series_bound(k, n + 1)
                self.assertLess(lo, Fraction(nxt["lower"]))
                self.assertGreater(hi, Fraction(nxt["upper"]))

    def test_known_value(self):
        # pi^2/6 lies between these rational bounds.
        r = series_bound(2, 10)
        self.assertLess(Fraction(r["lower"]), Fraction(1644934, 1000000))
        self.assertGreater(Fraction(r["upper"]), Fraction(1644934, 1000000))

    def test_invalid(self):
        for k, n in [(1, 1), (2, 0), (True, 1), (2, 1001), (101, 1)]:
            with self.assertRaises(ValueError):
                series_bound(k, n)

    def test_scope(self):
        self.assertEqual(research_report()["rh_status"], "NOT_ESTABLISHED")
