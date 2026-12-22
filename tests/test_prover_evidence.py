from hashlib import sha256
from types import SimpleNamespace
import unittest
from imia.assumption_closure import Assumption
from imia.execution_attestation import ExecutionStatement
from imia.verification_provenance import VerificationProvenance
from imia.evidence_policy import EvidencePolicy
from imia.prover_evidence import ProverEvidence, assess_prover_evidence


def digest(x):
    return sha256(x).hexdigest()


class ProverEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.p = VerificationProvenance(digest(b"candidate"), digest(b"theorem"),
            "lean-test", digest(b"deps"), "reviewer", "run-1")
        self.s = ExecutionStatement(self.p, ("base",), (Assumption("base"),), digest(b"result"), "success")
        self.bundle = SimpleNamespace(obligation_id="o", candidate=b"candidate",
            theorem=b"theorem", result=b"result", statement=self.s)
        self.e = ProverEvidence("o", self.s, b"receipt")
        self.policy = EvidencePolicy("lean-test", digest(b"deps"),
            frozenset({"reviewer"}), frozenset({"base"}))

    def assess(self, e, authenticate=lambda data, receipt: receipt == b"receipt"):
        return assess_prover_evidence(e, self.bundle, obligation_id="o",
            policy=self.policy, producer_environment="producer",
            authenticate=authenticate)

    def test_acceptance_is_not_proof(self):
        result = self.assess(self.e)
        self.assertTrue(result.accepted, result.errors)
        self.assertEqual(result.proof_validity, "NOT_ASSESSED")

    def test_missing_and_untrusted(self):
        self.assertFalse(self.assess(None).accepted)
        self.assertFalse(self.assess(self.e, lambda *_: False).accepted)

    def test_wrong_obligation_and_stale_artifact(self):
        self.assertFalse(self.assess(ProverEvidence("other", self.s, b"receipt")).accepted)
        self.bundle.candidate = b"changed"
        self.assertFalse(self.assess(self.e).accepted)

    def test_same_environment_rejected(self):
        self.policy = EvidencePolicy("lean-test", digest(b"deps"),
            frozenset({"producer"}), frozenset({"base"}))
        from dataclasses import replace
        s = replace(self.s, provenance=replace(self.p, environment_id="producer"))
        self.bundle.statement = s
        self.assertFalse(self.assess(ProverEvidence("o", s, b"receipt")).accepted)

    def test_failed_execution(self):
        from dataclasses import replace
        s = replace(self.s, outcome="failure")
        self.bundle.statement = s
        self.assertFalse(self.assess(ProverEvidence("o", s, b"receipt")).accepted)
