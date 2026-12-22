import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from imia.identity_certificate import construct
from imia.cross_theory_translation import translate, replay


class CrossTheoryTranslationTests(unittest.TestCase):
    def test_translation_and_scope(self):
        c = construct([1, -2, 3], [1, -2, 3])
        artifact = translate(c)
        self.assertTrue(replay(c, artifact))
        p = artifact["payload"]
        self.assertEqual(p["source_theory"], "finite ascending coefficient lists over Int")
        self.assertEqual(p["target_theory"], "integer-valued functions Int -> Int")
        self.assertFalse(p["reflection_proved"])
        self.assertIn("∀ x : Int", p["source"])

    def test_reject_unequal_and_tampering(self):
        with self.assertRaises(ValueError):
            translate(construct([1], [2]))
        c = construct([0], [0])
        artifact = translate(c)
        artifact["payload"]["target_theory"] = "real polynomials"
        self.assertFalse(replay(c, artifact))

    def test_budget(self):
        with self.assertRaises(ValueError):
            translate(construct([10**9 + 1], [10**9 + 1]))

    @unittest.skipUnless(shutil.which("lean"), "Lean unavailable")
    def test_lean_checks_translation(self):
        c = construct([1, -2, 3], [1, -2, 3])
        artifact = translate(c)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "Translation.lean"
            path.write_text(artifact["payload"]["source"], encoding="utf-8")
            subprocess.run(["lean", str(path)], check=True, timeout=60,
                           capture_output=True, text=True)


if __name__ == "__main__":
    unittest.main()
