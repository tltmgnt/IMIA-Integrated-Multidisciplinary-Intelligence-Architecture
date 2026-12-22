import unittest
from dataclasses import replace
from imia.evidence_policy import EvidencePolicy, evaluate_evidence
from imia.verification_provenance import VerificationProvenance
from imia.assumption_closure import Assumption

class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.record = VerificationProvenance("a"*64, "b"*64, "lean-pinned", "c"*64, "review", "run")
        self.policy = EvidencePolicy("lean-pinned", "c"*64, frozenset({"review"}), frozenset({"axiom"}))
    def check(self, record):
        return evaluate_evidence(record, policy=self.policy, candidate_digest="a"*64,
            theorem_digest="b"*64, producer_environment="producer",
            roots=("axiom",), assumptions=(Assumption("axiom"),))
    def test_valid(self):
        self.assertEqual(self.check(self.record), ())
    def test_toolchain(self):
        self.assertIn("toolchain policy mismatch", self.check(replace(self.record, toolchain="other")))
    def test_dependencies(self):
        self.assertIn("dependency policy mismatch", self.check(replace(self.record, dependency_digest="d"*64)))
    def test_environment(self):
        self.assertIn("environment not allowed", self.check(replace(self.record, environment_id="unknown")))
    def test_candidate(self):
        self.assertIn("candidate mismatch", self.check(replace(self.record, candidate_digest="d"*64)))
