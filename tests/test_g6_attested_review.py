import unittest
from dataclasses import replace
from imia.g6_attested_review import evaluate_g6_review, identity_digest, theorem_digest
from imia.g6_candidate_execution import _digest, SCHEMA
from imia.execution_attestation import ExecutionStatement, statement_bytes
from imia.verification_provenance import VerificationProvenance
from imia.evidence_policy import EvidencePolicy
from imia.assumption_closure import Assumption

def record(payload):
    return {"payload": payload, "sha256": _digest(payload)}

class AttestedReviewTests(unittest.TestCase):
    def setUp(self):
        self.p = dict(schema=SCHEMA, candidate_id="c", specification_id="s",
            target_claim_id="t", theorem_name="lemma", proposition="True",
            source_path="Proof.lean", source_sha256="a"*64,
            status="LEAN_ACCEPTED", return_code=0, proof_registry_mutated=False,
            claim_promoted=False, proof_validity="NOT_ASSESSED",
            tool_output={"axiom_report_line": "axioms: none"})
        self.original = record(self.p)
        self.replay = record(dict(self.p, execution_recorded_at="later"))
        self.cd = identity_digest(self.p)
        self.td = theorem_digest(self.p)
        prov = VerificationProvenance(self.cd, self.td, "lean", "b"*64, "review", "run")
        self.statement = ExecutionStatement(prov, ("ax",), (Assumption("ax"),),
                                            self.replay["sha256"], "success")
        self.signed = statement_bytes(self.statement)
        self.policy = EvidencePolicy("lean", "b"*64, frozenset({"review"}), frozenset({"ax"}))
    def check(self, original=None, replay=None, statement=None, token=b"test"):
        return evaluate_g6_review(original or self.original, replay or self.replay,
            statement or self.statement, token,
            authenticate=lambda data, sig: data == self.signed and sig == b"test",
            policy=self.policy, reviewed_candidate_digest=self.cd,
            reviewed_theorem_digest=self.td, producer_environment="producer")
    def test_valid_non_promoting(self):
        result = self.check()
        self.assertTrue(result["eligible_for_review"])
        self.assertFalse(result["claim_promoted"])
        self.assertEqual(result["proof_validity"], "NOT_ASSESSED")
    def test_tampered_record(self):
        bad = dict(self.replay, sha256="f"*64)
        self.assertFalse(self.check(replay=bad)["eligible_for_review"])
    def test_different_candidate(self):
        bad = record(dict(self.p, candidate_id="other"))
        self.assertIn("replay candidate identity mismatch", self.check(replay=bad)["errors"])
    def test_axiom_mismatch(self):
        bad = record(dict(self.p, tool_output={"axiom_report_line": "different"}))
        self.assertIn("axiom report mismatch", self.check(replay=bad)["errors"])
    def test_attestation_required(self):
        self.assertFalse(self.check(token=b"")["eligible_for_review"])
        self.assertFalse(self.check(statement=replace(self.statement, outcome="failure"))["eligible_for_review"])
    def test_failed_execution(self):
        bad = record(dict(self.p, status="LEAN_REJECTED", return_code=1))
        self.assertFalse(self.check(replay=bad)["eligible_for_review"])
    def test_malformed(self):
        self.assertFalse(self.check(replay={"payload": {}})["eligible_for_review"])
