import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from imia.identity_certificate import construct
from imia.lean_generalization import export, validate_export


class LeanGeneralizationTests(unittest.TestCase):
    def test_export_universal(self):
        c = construct([1, -2, 3], [1, -2, 3])
        a = export(c)
        self.assertTrue(validate_export(c, a))
        self.assertIn("∀ x : Int", a["payload"]["source"])
        self.assertEqual(a["formal_status"], "PENDING_EXTERNAL_CHECK")
        self.assertFalse(a["millennium_solution"])

    def test_reject_invalid_and_tampered(self):
        with self.assertRaises(ValueError):
            export(construct([1], [2]))
        c = construct([1], [1])
        a = export(c)
        a["payload"]["source"] += "axiom fake : False"
        self.assertFalse(validate_export(c, a))
        c["payload"]["lhs"][0] = 2
        self.assertFalse(validate_export(c, a))

    def test_budget(self):
        with self.assertRaises(ValueError):
            export(construct([10**9 + 1], [10**9 + 1]))

    @unittest.skipUnless(shutil.which("lean"), "Lean unavailable")
    def test_lean_checks_generated_theorem(self):
        for coeffs in ([0], [1, -2, 3]):
            a = export(construct(coeffs, coeffs))
            with tempfile.TemporaryDirectory() as d:
                p = Path(d) / "Generalization.lean"
                p.write_text(a["payload"]["source"], encoding="utf-8")
                subprocess.run(["lean", str(p)], check=True, timeout=60,
                               capture_output=True, text=True)


if __name__ == "__main__":
    unittest.main()
