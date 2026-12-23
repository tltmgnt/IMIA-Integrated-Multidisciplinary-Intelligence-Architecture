"""Regression checks for the declared finite probes, not theorem proofs."""
import unittest
from fractions import Fraction

from imia.six_campaign_cycle import probe


class ProbeOutputTests(unittest.TestCase):
    def test_reciprocal_square_sum(self):
        result = probe("riemann-hypothesis")
        self.assertEqual(Fraction(*result["output"]),
                         sum((Fraction(1, n*n) for n in range(1, 101)), Fraction()))

    def test_diffusion(self):
        result = probe("navier-stokes")
        self.assertEqual(result["output"], [0, 1/1024, 0, -1/1024])

    def test_plaquette(self):
        self.assertEqual(probe("yang-mills-mass-gap")["output"], [-1.0, 0.0])

    def test_triangle(self):
        self.assertEqual(probe("hodge-conjecture")["output"], [0, 0, 0])

    def test_curve(self):
        self.assertEqual(probe("birch-swinnerton-dyer")["output"],
                         {"points": 8, "trace": 0})

    def test_sat(self):
        self.assertEqual(probe("p-vs-np")["output"],
                         [[1, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 1]])
