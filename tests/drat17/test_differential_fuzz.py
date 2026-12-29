"""Regression tests for seeded DRAT differential fuzz case generation."""
import random
import unittest

from differential_fuzz import make_case


class DifferentialFuzzGenerationTests(unittest.TestCase):
    def test_malformed_cases_use_satisfiable_base_formula(self):
        for seed in range(64):
            cnf, proof, expected = make_case(random.Random(seed), "reject-malformed", seed)
            self.assertEqual(cnf, b"p cnf 1 1\n1 0\n")
            self.assertEqual(expected, {"rust": "rejected", "cpp17": "rejected", "drat_trim": "rejected"})
            self.assertTrue(proof)


    def test_post_terminal_semantic_records_encode_profile_divergence(self):
        # The deterministic seed sweep must encounter a semantic suffix; the bounded Rust profile rejects it,
        # while C++17 and pinned DRAT-trim treat post-empty records as redundant.
        for seed in range(128):
            _, proof, expected = make_case(random.Random(seed), "valid-trailing-record", seed)
            if b"c ignored tail" not in proof:
                self.assertEqual(expected, {
                    "rust": "rejected", "cpp17": "accepted", "drat_trim": "accepted"
                })
                return
        self.fail("seeded generator did not produce a semantic suffix")

    def test_post_terminal_comment_is_accepted_by_all_profiles(self):
        for seed in range(128):
            _, proof, expected = make_case(random.Random(seed), "valid-trailing-record", seed)
            if b"c ignored tail" in proof:
                self.assertEqual(expected, {
                    "rust": "accepted", "cpp17": "accepted", "drat_trim": "accepted"
                })
                return
        self.fail("seeded generator did not produce the trailing-comment variant")

    def test_generation_is_seed_reproducible(self):
        def campaign(seed):
            rng = random.Random(seed)
            return [make_case(rng, family, index)
                    for family in ("valid-empty", "valid-trailing-record",
                                   "reject-incomplete", "reject-non-rup",
                                   "reject-out-of-range", "reject-malformed")
                    for index in range(32)]
        self.assertEqual(campaign(20261228), campaign(20261228))
        self.assertNotEqual(campaign(20261228), campaign(20261229))


if __name__ == "__main__":
    unittest.main()
