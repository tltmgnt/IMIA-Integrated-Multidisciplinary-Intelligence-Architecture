import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from imia.canonical_polynomial_coefficients import (
    construct_canonical_artifact, normalize_coefficients, replay,
)


class CanonicalPolynomialCoefficientTests(unittest.TestCase):
    def test_trailing_zero_normalization(self):
        self.assertEqual(normalize_coefficients([1, 2, 0, 0]), [1, 2])
        self.assertEqual(normalize_coefficients([0, 0, 0]), [])
        self.assertEqual(normalize_coefficients([]), [])

    def test_equal_semantics_get_same_canonical_list(self):
        a = construct_canonical_artifact([1, -2, 3])
        b = construct_canonical_artifact([1, -2, 3, 0, 0])
        self.assertEqual(a["payload"]["normalized_coefficients"],
                         b["payload"]["normalized_coefficients"])
        self.assertTrue(replay(a))
        self.assertTrue(replay(b))

    def test_replay_detects_tampering(self):
        artifact = construct_canonical_artifact([4, 0])
        artifact["payload"]["normalized_coefficients"] = [4, 0]
        self.assertFalse(replay(artifact))

    def test_rejects_invalid_and_oversized_values(self):
        with self.assertRaises(ValueError):
            normalize_coefficients([True])
        with self.assertRaises(ValueError):
            normalize_coefficients([10**9 + 1])
        with self.assertRaises(ValueError):
            normalize_coefficients([0] * 257)

    @unittest.skipUnless(shutil.which("lake"), "Lake unavailable")
    def test_pinned_lean_project_builds_canonical_coefficients(self):
        root = Path(__file__).resolve().parents[1] / "formal" / "lean"
        subprocess.run(
            ["lake", "env", "lean", "IMIA/CanonicalCoefficients.lean"],
            cwd=root, check=True, timeout=180, capture_output=True, text=True,
        )


if __name__ == "__main__":
    unittest.main()
