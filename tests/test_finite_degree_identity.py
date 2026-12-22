import unittest

from imia.finite_degree_identity import (
    construct_finite_degree_identity_certificate,
    replay_finite_degree_identity_certificate,
)


class FiniteDegreeIdentityTests(unittest.TestCase):
    def test_degree_bounded_identity_certificate_replays(self):
        artifact = construct_finite_degree_identity_certificate(
            [2, 3, 1], [2, 3, 1, 0], [-2, -1, 0, 1]
        )
        self.assertTrue(replay_finite_degree_identity_certificate(artifact))
        self.assertEqual(artifact["payload"]["degree_bound"], 2)
        self.assertEqual(artifact["payload"]["sample_count"], 4)

    def test_rejects_insufficient_number_of_points(self):
        with self.assertRaises(ValueError):
            construct_finite_degree_identity_certificate([1, 2, 3], [1, 2, 3], [0, 1])

    def test_rejects_duplicate_points(self):
        with self.assertRaises(ValueError):
            construct_finite_degree_identity_certificate([1], [1], [0, 0])

    def test_rejects_disagreement(self):
        with self.assertRaises(ValueError):
            construct_finite_degree_identity_certificate([0], [1], [0])

    def test_replay_rejects_tampered_degree_bound(self):
        artifact = construct_finite_degree_identity_certificate([4], [4], [0])
        artifact["payload"]["degree_bound"] = 99
        self.assertFalse(replay_finite_degree_identity_certificate(artifact))

    def test_does_not_claim_finite_samples_alone_are_proof(self):
        artifact = construct_finite_degree_identity_certificate([5], [5], [0])
        self.assertFalse(artifact["payload"]["finite_samples_alone_are_proof"])
        self.assertFalse(artifact["payload"]["millennium_solution"])


if __name__ == "__main__":
    unittest.main()
