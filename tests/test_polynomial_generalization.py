import unittest
from imia.identity_certificate import construct
from imia.polynomial_generalization import (
    construct_generalization, replay, evaluate, check_sample,
)


class GeneralizationTests(unittest.TestCase):
    def test_general_argument(self):
        c = construct([1, 2, 1], [1, 2, 1])
        a = construct_generalization(c)
        self.assertTrue(replay(c, a))
        self.assertFalse(a["payload"]["formal_proof_checked"])
        self.assertEqual(a["payload"]["domain"], "all integers")
        for x in [-10, -1, 0, 1, 20]:
            self.assertTrue(check_sample(c, x)["equal"])
        self.assertEqual(evaluate([1, 2, 1], 3), 16)

    def test_reject_unequal(self):
        c = construct([1, 1], [1, 2])
        with self.assertRaises(ValueError):
            construct_generalization(c)
        self.assertFalse(check_sample(c, 1)["equal"])

    def test_tampering(self):
        c = construct([1], [1])
        a = construct_generalization(c)
        a["payload"]["domain"] = "all real numbers"
        self.assertFalse(replay(c, a))
        c["payload"]["rows"][0][1] = 9
        with self.assertRaises(ValueError):
            construct_generalization(c)

    def test_sample_is_not_proof(self):
        c = construct([0, 1], [0, 2])
        self.assertTrue(check_sample(c, 0)["equal"])
        self.assertFalse(check_sample(c, 0)["universal_proof"])
        with self.assertRaises(ValueError):
            construct_generalization(c)

    def test_integer_domain(self):
        with self.assertRaises(ValueError):
            evaluate([1], 1.5)


if __name__ == "__main__":
    unittest.main()
