"""Real Lean replay across multiple obligations; upstream graph is a fixture."""
import os
import shutil
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

from imia.lean_runner import run_lean, digest
from imia.lean_integrity import audit_command
from imia.replay_gate import assess_replay_gate


@unittest.skipUnless(os.environ.get("IMIA_REAL_LEAN") == "1",
                     "set IMIA_REAL_LEAN=1 to run real Lean")
class RealLeanGraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exe = shutil.which("lean")
        if not cls.exe:
            raise RuntimeError("Lean is required")

    def fixture(self, name, proof=b"by trivial"):
        theorem = ("theorem " + name + " : True := ").encode()
        candidate = proof + audit_command(name)
        run = run_lean(theorem, candidate, executable=self.exe)
        bundle = NS(theorem=theorem, candidate=candidate, result=run.result_bytes())
        binding = (name, digest(theorem), digest(candidate))
        return bundle, run, binding

    def assess(self, reachable, bundles, runs, names, bindings):
        # Only the upstream graph is stubbed. Integrity audits and replay
        # execute normally, including real Lean processes.
        graph = NS(review_ready=True,
                   assessments=[NS(obligation_id=x) for x in reachable])
        with patch("imia.integrity_gate.assess_prover_evidence_graph",
                   return_value=graph):
            return assess_replay_gate([], "root", {}, {}, bundles, {}, {}, {}, {},
                policy=None, producer_environment=None, authenticate=None,
                runs=runs, theorem_names=names, allowed_axioms=frozenset(),
                reviewed_bindings=bindings, executable=self.exe)

    def test_all_reachable_replayed(self):
        a, ar, ab = self.fixture("alpha")
        b, br, bb = self.fixture("beta")
        g = self.assess(["a", "b"], {"a": a, "b": b},
            {"a": ar, "b": br}, {"a": "alpha", "b": "beta"},
            {"a": ab, "b": bb})
        self.assertTrue(g.review_ready, g)
        self.assertEqual([x for x, _ in g.replays], ["a", "b"])
        self.assertTrue(all(r.accepted for _, r in g.replays))
        self.assertEqual(g.proof_validity, "NOT_ASSESSED")

    def test_missing_reachable_binding_blocks(self):
        a, ar, ab = self.fixture("alpha")
        b, br, bb = self.fixture("beta")
        g = self.assess(["a", "b"], {"a": a, "b": b},
            {"a": ar, "b": br}, {"a": "alpha", "b": "beta"}, {"a": ab})
        self.assertFalse(g.review_ready)
        self.assertIsNone(dict(g.replays)["b"])

    def test_sorry_in_dependency_blocks(self):
        a, ar, ab = self.fixture("alpha")
        b, br, bb = self.fixture("beta", b"by sorry")
        g = self.assess(["a", "b"], {"a": a, "b": b},
            {"a": ar, "b": br}, {"a": "alpha", "b": "beta"},
            {"a": ab, "b": bb})
        self.assertFalse(g.review_ready)
        self.assertFalse(dict(g.integrity.audits)["b"].accepted)

    def test_unreachable_obligation_not_replayed(self):
        a, ar, ab = self.fixture("alpha")
        b, br, bb = self.fixture("beta", b"by sorry")
        g = self.assess(["a"], {"a": a, "b": b},
            {"a": ar, "b": br}, {"a": "alpha", "b": "beta"},
            {"a": ab, "b": bb})
        self.assertTrue(g.review_ready, g)
        self.assertEqual([x for x, _ in g.replays], ["a"])

    def test_mismatched_review_binding_blocks(self):
        a, ar, ab = self.fixture("alpha")
        b, br, bb = self.fixture("beta")
        g = self.assess(["a", "b"], {"a": a, "b": b},
            {"a": ar, "b": br}, {"a": "alpha", "b": "beta"},
            {"a": ab, "b": ab})
        self.assertFalse(g.review_ready)
        self.assertFalse(dict(g.replays)["b"].accepted)
