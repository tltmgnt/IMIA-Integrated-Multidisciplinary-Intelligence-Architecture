import unittest

from imia.normalized_polynomial_bridge import construct_bridge_artifact, replay


class NormalizedPolynomialBridgeTests(unittest.TestCase):
    def test_trailing_zero_variants_share_bridge_identity(self):
        a = construct_bridge_artifact([3, -2, 5])
        b = construct_bridge_artifact([3, -2, 5, 0, 0])
        self.assertEqual(a, b)

    def test_zero_has_unique_empty_encoding(self):
        self.assertEqual(
            construct_bridge_artifact([0, 0])["payload"]["normalized_coefficients"],
            [],
        )

    def test_replay_rejects_changed_theorem_claim(self):
        artifact = construct_bridge_artifact([1, 4])
        artifact["payload"]["universal_domain"] = "sampled integers"
        self.assertFalse(replay(artifact))

    def test_finite_samples_are_not_claimed_as_proof(self):
        artifact = construct_bridge_artifact([1])
        self.assertFalse(artifact["payload"]["finite_sample_is_proof"])
        self.assertFalse(artifact["payload"]["millennium_solution"])


if __name__ == "__main__":
    unittest.main()
