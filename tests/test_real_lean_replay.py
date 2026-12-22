"""Opt-in real Lean integration tests; CI sets IMIA_REAL_LEAN=1."""
import os
import shutil
import unittest

from imia.lean_runner import run_lean, digest
from imia.lean_integrity import audit_command, assess_integrity
from imia.lean_replay import assess_replay


@unittest.skipUnless(os.environ.get("IMIA_REAL_LEAN") == "1",
                     "set IMIA_REAL_LEAN=1 to run real Lean")
class RealLeanReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exe = shutil.which("lean")
        if not cls.exe:
            raise RuntimeError("Lean is required for integration tests")

    def fixture(self, proof):
        theorem = b"theorem demo : True := "
        candidate = proof + audit_command("demo")
        run = run_lean(theorem, candidate, executable=self.exe)
        return theorem, candidate, run

    def test_valid_replay(self):
        t, c, run = self.fixture(b"by trivial")
        self.assertTrue(run.successful, run.stderr + run.stdout)
        result = assess_replay(run, theorem=t, candidate=c,
            result=run.result_bytes(), theorem_name="demo",
            reviewed_binding=("demo", digest(t), digest(c)),
            allowed_axioms=frozenset(), executable=self.exe)
        self.assertTrue(result.accepted, result.errors)
        self.assertEqual(result.proof_validity, "NOT_ASSESSED")

    def test_invalid_proof(self):
        t, c, run = self.fixture(b"by exact False.elim (by contradiction)")
        self.assertFalse(run.successful)
        audit = assess_integrity(run, theorem=t, candidate=c,
            result=run.result_bytes(), theorem_name="demo",
            allowed_axioms=frozenset())
        self.assertFalse(audit.accepted)

    def test_sorry_rejected(self):
        t, c, run = self.fixture(b"by sorry")
        self.assertTrue(run.successful, run.stderr + run.stdout)
        audit = assess_integrity(run, theorem=t, candidate=c,
            result=run.result_bytes(), theorem_name="demo",
            allowed_axioms=frozenset({"sorryAx"}))
        self.assertFalse(audit.accepted)
        self.assertIn("prohibited axiom", audit.errors)

    def test_changed_candidate_rejected(self):
        t, c, run = self.fixture(b"by trivial")
        result = assess_replay(run, theorem=t, candidate=c + b" ",
            result=run.result_bytes(), theorem_name="demo",
            reviewed_binding=("demo", digest(t), digest(c)),
            allowed_axioms=frozenset(), executable=self.exe)
        self.assertFalse(result.accepted)
