"""Unit tests for E23 metamorphic DRAT transformation generation."""
import unittest

from metamorphic_drat import BASE_CLAUSES, BASE_PROOF, transform


class MetamorphicDratTests(unittest.TestCase):
    def test_seed_is_deterministic(self):
        self.assertEqual(transform(42), transform(42))
        self.assertNotEqual(transform(42), transform(43))

    def test_transform_preserves_declared_shape(self):
        for seed in range(128):
            cnf, proof, metadata = transform(seed)
            self.assertIn(b"p cnf 2 4", cnf)
            self.assertEqual(len(metadata["clause_order"]), len(BASE_CLAUSES))
            self.assertEqual(len(BASE_PROOF), 3)
            self.assertEqual(proof.count(b"0"), 3)\n            self.assertNotIn(b"\\t", proof)
            self.assertEqual(len(cnf.splitlines()), 5)
            for line in proof.decode("ascii").splitlines():
                tokens = line.split()
                self.assertEqual(tokens[-1], "0")
                self.assertTrue(all(abs(int(token)) <= 2 for token in tokens[:-1]))

    def test_sign_flips_are_independent_valid_choices(self):
        for seed in range(128):
            _, _, metadata = transform(seed)
            self.assertEqual(sorted(metadata["variable_permutation"]), [1, 2])
            self.assertEqual(set(metadata["sign_flips"]), {1, 2})
            self.assertTrue(all(value in (-1, 1) for value in metadata["sign_flips"].values()))


if __name__ == "__main__":
    unittest.main()
