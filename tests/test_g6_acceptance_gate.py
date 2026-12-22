import unittest
from imia.g6_acceptance_gate import assess_acceptance
from imia.g6_candidate_execution import _digest, SCHEMA
from imia.g6_registry_binding import attach_execution
from imia.proof_registry import Claim, ProofRegistry, TheoremClaimTraceability


class GateTests(unittest.TestCase):
    def setUp(self):
        p = dict(schema=SCHEMA, candidate_id="c", target_claim_id="claim",
                 proposition="P", theorem_name="T", source_sha256="a"*64,
                 status="LEAN_ACCEPTED", return_code=0, reviewer="spec-reviewer",
                 tool_output={"axiom_report_line": "'T' depends on axioms: [propext]"},
                 proof_registry_mutated=False, claim_promoted=False, proof_validity="NOT_ASSESSED")
        self.record = {"payload": p, "sha256": _digest(p)}
        self.registry = attach_execution(ProofRegistry(claims=[Claim("claim", "P")]), self.record)
        self.eid = self.registry.formal_checks[0].id
        self.registry.traceability_reviews.append(TheoremClaimTraceability(
            id="review", claim_id="claim", formal_check_id=self.eid, decision="APPROVED",
            statement_match=True, reviewer="independent", review_record_id="review-1",
            mapping_rationale="Reviewed exact correspondence", assumption_ids=(),
            artifact_sha256="b"*64))

    def test_default_rejects_axiom(self):
        self.assertFalse(assess_acceptance(self.registry, self.eid, "review")["eligible"])

    def test_explicit_allowlist(self):
        result = assess_acceptance(self.registry, self.eid, "review", allowed_axioms=frozenset({"propext"}))
        self.assertTrue(result["eligible"])
        self.assertFalse(result["claim_promoted"])
        self.assertEqual(self.registry.claims[0].status, "PROPOSED")

    def test_missing_review(self):
        self.assertFalse(assess_acceptance(self.registry, self.eid, "missing")["eligible"])

    def test_tampering(self):
        self.record["payload"]["proposition"] = "Q"
        self.assertFalse(assess_acceptance(self.registry, self.eid, "review", allowed_axioms=frozenset({"propext"}))["eligible"])

    def test_same_reviewer(self):
        from dataclasses import replace
        self.registry.traceability_reviews[0] = replace(self.registry.traceability_reviews[0], reviewer="spec-reviewer")
        self.assertFalse(assess_acceptance(self.registry, self.eid, "review", allowed_axioms=frozenset({"propext"}))["eligible"])


if __name__ == "__main__":
    unittest.main()
