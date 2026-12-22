import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from imia.polynomial_representation_equivalence import (
    construct_equivalence, replay,
)


class PolynomialRepresentationEquivalenceTests(unittest.TestCase):
    def test_exports_preservation_and_reflection(self):
        artifact = construct_equivalence([1, -2, 3], [1, -2, 3])
        self.assertTrue(replay(artifact))
        payload = artifact["payload"]
        self.assertIn("p = q ↔ ∀ x : Int", payload["source"])
        self.assertIn("Polynomial.funext", payload["source"])
        self.assertIn("∀ x : Int", payload["source"])
        self.assertEqual(payload["formal_status"], "PENDING_LEAN_EXECUTION")
        self.assertFalse(payload["raw_list_injectivity"])

    def test_trailing_zero_representation_caveat(self):
        artifact = construct_equivalence([1, 2], [1, 2, 0])
        self.assertTrue(replay(artifact))
        self.assertIn("trailing zero", artifact["payload"]["raw_list_caveat"])

    def test_replay_detects_tampering(self):
        artifact = construct_equivalence([0], [0])
        artifact["payload"]["reflection"] = "finite sample equality"
        self.assertFalse(replay(artifact))

    def test_rejects_non_integer_and_oversized_input(self):
        with self.assertRaises(ValueError):
            construct_equivalence([True], [True])
        with self.assertRaises(ValueError):
            construct_equivalence([10**9 + 1], [10**9 + 1])
        with self.assertRaises(ValueError):
            construct_equivalence(list(range(257)), [0])

    @unittest.skipUnless(shutil.which("lake"), "Lake unavailable")
    def test_pinned_lean_project_builds_equivalence(self):
        root = Path(__file__).resolve().parents[1] / "formal" / "lean"
        subprocess.run(
            ["lake", "env", "lean", "IMIA/PolynomialEquivalence.lean"],
            cwd=root, check=True, timeout=180, capture_output=True, text=True,
        )


if __name__ == "__main__":
    unittest.main()
