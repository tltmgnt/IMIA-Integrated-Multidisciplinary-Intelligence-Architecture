import shutil
import subprocess
import unittest
from unittest.mock import patch
from imia.lean_runner import run_lean, assess_lean_result, lean_source


class LeanRunnerTests(unittest.TestCase):
    @patch("imia.lean_runner.subprocess.run")
    def test_success_and_stale_result(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, "ok", "")
        theorem, candidate = b"theorem t : True := ", b"by trivial"
        result = run_lean(theorem, candidate, executable="lean")
        self.assertTrue(result.successful)
        self.assertEqual(assess_lean_result(result, theorem=theorem,
            candidate=candidate, result=result.result_bytes()), ())
        self.assertIn("candidate mismatch", assess_lean_result(result,
            theorem=theorem, candidate=b"by sorry", result=result.result_bytes()))
        self.assertIn("result mismatch", assess_lean_result(result,
            theorem=theorem, candidate=candidate, result=b"other"))

    @patch("imia.lean_runner.subprocess.run")
    def test_timeout(self, run):
        run.side_effect = subprocess.TimeoutExpired("lean", 1)
        result = run_lean(b"x", b"y", executable="lean", timeout_seconds=1)
        self.assertFalse(result.successful)
        self.assertIn("Lean execution unsuccessful", assess_lean_result(result,
            theorem=b"x", candidate=b"y", result=result.result_bytes()))

    @unittest.skipUnless(shutil.which("lean"), "Lean not installed")
    def test_real_lean(self):
        result = run_lean(b"theorem t : True := ", b"by trivial",
                          executable=shutil.which("lean"))
        self.assertTrue(result.successful, result.stderr)
        bad = run_lean(b"theorem t : False := ", b"by trivial",
                       executable=shutil.which("lean"))
        self.assertFalse(bad.successful)
