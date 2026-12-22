import unittest
from dataclasses import replace
from imia.verification_provenance import VerificationProvenance, provenance_errors

class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.record = VerificationProvenance("a"*64, "b"*64, "lean-test", "c"*64, "review", "run1")
    def check(self, record):
        return provenance_errors(record, candidate_digest="a"*64, theorem_digest="b"*64,
                                 producer_environment="producer", allowed_environments=frozenset({"review"}))
    def test_valid_metadata(self):
        self.assertEqual(self.check(self.record), ())
    def test_identity_mismatch(self):
        self.assertIn("candidate mismatch", self.check(replace(self.record, candidate_digest="d"*64)))
        self.assertIn("theorem mismatch", self.check(replace(self.record, theorem_digest="d"*64)))
    def test_environment(self):
        errors = self.check(replace(self.record, environment_id="producer"))
        self.assertIn("same environment", errors)
        self.assertIn("environment not allowed", errors)
    def test_missing_and_invalid(self):
        self.assertIn("invalid dependency_digest", self.check(replace(self.record, dependency_digest="")))
        self.assertIn("missing toolchain or run id", self.check(replace(self.record, run_id="")))
