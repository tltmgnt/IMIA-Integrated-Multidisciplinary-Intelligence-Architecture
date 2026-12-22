import unittest
from unittest.mock import patch
from imia.g6_dependency_provenance import evaluate_dependency_provenance


class ProvenanceGateTests(unittest.TestCase):
    def evaluate(self):
        return evaluate_dependency_provenance(
            {}, {"payload": {"complete": False}}, object(), b"attestation",
            authenticate=lambda a, b: False, policy=None, candidate_digest="a",
            theorem_digest="b", producer_environment="env")

    @patch("imia.g6_dependency_provenance.bind_candidate", side_effect=ValueError("bad"))
    def test_invalid_binding(self, _):
        self.assertFalse(self.evaluate()["accepted"])

    @patch("imia.g6_dependency_provenance.bind_candidate", return_value={"sha256": "binding"})
    @patch("imia.g6_dependency_provenance.evaluate_attestation", return_value=("authentication failed",))
    def test_failed_attestation(self, attest, _):
        self.assertFalse(self.evaluate()["accepted"])
        self.assertEqual(attest.call_args.kwargs["expected_result_digest"], "binding")

    @patch("imia.g6_dependency_provenance.bind_candidate", return_value={"sha256": "binding"})
    @patch("imia.g6_dependency_provenance.evaluate_attestation", return_value=())
    def test_accepted_binding_not_proof(self, attest, _):
        result = self.evaluate()
        self.assertTrue(result["accepted"])
        self.assertFalse(result["reported_graph_complete"])
        self.assertEqual(result["proof_validity"], "NOT_ASSESSED")
