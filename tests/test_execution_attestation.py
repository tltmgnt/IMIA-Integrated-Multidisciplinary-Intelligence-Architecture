import unittest
from dataclasses import replace
from imia.execution_attestation import ExecutionStatement, evaluate_attestation, statement_bytes
from imia.verification_provenance import VerificationProvenance
from imia.assumption_closure import Assumption
from imia.evidence_policy import EvidencePolicy

class AttestationTests(unittest.TestCase):
    def setUp(self):
        p = VerificationProvenance("a"*64, "b"*64, "lean", "c"*64, "review", "run")
        self.s = ExecutionStatement(p, ("axiom",), (Assumption("axiom"),), "d"*64, "success")
        self.policy = EvidencePolicy("lean", "c"*64, frozenset({"review"}), frozenset({"axiom"}))
        self.signed = statement_bytes(self.s)
    def check(self, s, attestation=b"test", verifier=None):
        return evaluate_attestation(s, attestation,
            authenticate=verifier or (lambda data, token: data == self.signed and token == b"test"),
            policy=self.policy, candidate_digest="a"*64, theorem_digest="b"*64,
            producer_environment="producer", expected_result_digest="d"*64)
    def test_valid(self):
        self.assertEqual(self.check(self.s), ())
    def test_tampering(self):
        self.assertIn("authentication failed", self.check(replace(self.s, outcome="failure")))
        self.assertIn("authentication failed", self.check(replace(self.s, roots=("other",))))
    def test_missing(self):
        self.assertIn("missing attestation", self.check(self.s, b""))
    def test_verifier_failure(self):
        def fail(data, token):
            raise ValueError("unavailable")
        self.assertIn("authentication failed", self.check(self.s, verifier=fail))
    def test_result_binding(self):
        self.assertIn("result mismatch", self.check(replace(self.s, result_digest="e"*64)))
    def test_untrusted_assumption(self):
        s = replace(self.s, roots=("other",), assumptions=(Assumption("other"),))
        self.assertIn("untrusted: other", self.check(s))
