"""Synthetic tests for Milestone 200 evidence/theorem binding gate."""
import hashlib
import unittest

from imia.evidence_theorem_equivalence_200 import (
    ExternalReviewerAttestation, TheoremEvidenceBinding,
    assess_problem_binding, evaluate_six_problem_equivalence,
    validate_evidence_theorem_equivalence_report,
)
from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS


def h(value):
    return hashlib.sha256(value.encode()).hexdigest()


def binding(problem):
    keys = ("statement_sha256", "theorem_declaration_sha256", "lean_source_sha256",
            "proof_artifact_sha256", "project_sha256", "toolchain_sha256",
            "environment_sha256", "replay_report_sha256", "prior_dossier_sha256")
    return TheoremEvidenceBinding(problem, "stmt-" + problem, 1, "candidate-1",
                                  "candidate_theorem", tuple((k, h(problem+k)) for k in keys))


def attestation(b, reviewer, org, nonce=None, decision="ACCEPT", digest=None):
    return ExternalReviewerAttestation(
        reviewer, org, "external mathematician", "qualification://record/" + reviewer,
        "statement-to-declaration semantic review", "no conflicts declared",
        "2026-12-22T00:00:00Z", "2027-12-22T00:00:00Z", decision,
        () if decision == "ACCEPT" else ("unresolved issue",),
        digest or b.binding_sha256, nonce or "nonce-" + reviewer,
        "key-" + reviewer, "trust-policy://v1", "signature-placeholder"
    )


class EvidenceTheoremEquivalenceTests(unittest.TestCase):
    def test_binding_accepts_all_required_digests(self):
        binding(OPEN_PROBLEM_IDS[0]).validate()

    def test_binding_rejects_unknown_problem(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            TheoremEvidenceBinding("poincare", b.statement_id, 1, b.candidate_id,
                                   b.theorem_name, b.bindings).validate()

    def test_binding_rejects_wrong_digest_format(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        broken = list(b.bindings); broken[0] = (broken[0][0], "bad")
        with self.assertRaises(ValueError):
            TheoremEvidenceBinding(b.problem_id, b.statement_id, 1, b.candidate_id,
                                   b.theorem_name, tuple(broken)).validate()

    def test_binding_rejects_missing_digest(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            TheoremEvidenceBinding(b.problem_id, b.statement_id, 1, b.candidate_id,
                                   b.theorem_name, b.bindings[:-1]).validate()

    def test_binding_rejects_duplicate_digest_key(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        duplicate = b.bindings[:-1] + (b.bindings[0],)
        with self.assertRaises(ValueError):
            TheoremEvidenceBinding(b.problem_id, b.statement_id, 1, b.candidate_id,
                                   b.theorem_name, duplicate).validate()

    def test_binding_rejects_bool_version(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            TheoremEvidenceBinding(b.problem_id, b.statement_id, True, b.candidate_id,
                                   b.theorem_name, b.bindings).validate()

    def test_attestation_rejects_empty_identity(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            attestation(b, "", "org").validate_shape()

    def test_attestation_rejects_bad_decision(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            attestation(b, "r", "o", decision="MAYBE").validate_shape()

    def test_attestation_requires_findings_for_reject(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        a = attestation(b, "r", "o")
        from dataclasses import replace
        with self.assertRaises(ValueError):
            replace(a, decision="REJECT").validate_shape()

    def test_attestation_rejects_findings_on_accept(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        from dataclasses import replace
        with self.assertRaises(ValueError):
            replace(attestation(b, "r", "o"), findings=("issue",)).validate_shape()

    def test_missing_trust_service_blocks_even_with_two_reviewers(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        result = assess_problem_binding(b, (attestation(b, "r1", "o1"),
                                             attestation(b, "r2", "o2")),
                                        trusted_signature_verifier=None)
        self.assertEqual(result.status, "BLOCKED_PENDING_TRUSTED_EXTERNAL_REVIEW")
        self.assertIn("EXTERNAL_TRUST_SERVICE_REQUIRED", result.findings)

    def test_bad_signature_blocks(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        result = assess_problem_binding(b, (attestation(b, "r1", "o1"),
                                             attestation(b, "r2", "o2")),
                                        trusted_signature_verifier=lambda *args: False)
        self.assertEqual(result.accepted_reviewer_count, 0)

    def test_valid_signature_still_requires_human_semantic_review(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        result = assess_problem_binding(b, (attestation(b, "r1", "o1"),
                                             attestation(b, "r2", "o2")),
                                        trusted_signature_verifier=lambda *args: True)
        self.assertEqual(result.status, "EVIDENCE_BINDING_CONSISTENT_REQUIRES_HUMAN_SEMANTIC_REVIEW")
        self.assertIn("HUMAN_SEMANTIC_EQUIVALENCE_REVIEW_REQUIRED", result.findings)

    def test_binding_mismatch_blocks_attestation(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        result = assess_problem_binding(b, (attestation(b, "r1", "o1", digest=h("wrong")),
                                             attestation(b, "r2", "o2")),
                                        trusted_signature_verifier=lambda *args: True)
        self.assertEqual(result.accepted_reviewer_count, 1)

    def test_duplicate_reviewer_rejected(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            assess_problem_binding(b, (attestation(b, "r", "o1"),
                                       attestation(b, "r", "o2")),
                                   trusted_signature_verifier=lambda *args: True)

    def test_duplicate_nonce_rejected(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            assess_problem_binding(b, (attestation(b, "r1", "o1", nonce="same"),
                                       attestation(b, "r2", "o2", nonce="same")),
                                   trusted_signature_verifier=lambda *args: True)

    def test_insufficient_organizations_blocks(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        result = assess_problem_binding(b, (attestation(b, "r1", "o"),
                                             attestation(b, "r2", "o")),
                                        trusted_signature_verifier=lambda *args: True)
        self.assertEqual(result.status, "BLOCKED_PENDING_TRUSTED_EXTERNAL_REVIEW")

    def test_rejected_review_blocks(self):
        b = binding(OPEN_PROBLEM_IDS[0])
        result = assess_problem_binding(b, (attestation(b, "r1", "o1", decision="REJECT"),
                                             attestation(b, "r2", "o2")),
                                        trusted_signature_verifier=lambda *args: True)
        self.assertEqual(result.accepted_reviewer_count, 1)

    def test_six_problem_report_conservative_without_inputs(self):
        bs = tuple(binding(p) for p in OPEN_PROBLEM_IDS)
        report = evaluate_six_problem_equivalence("audit-200", bs,
            {p: () for p in OPEN_PROBLEM_IDS})
        self.assertEqual(report.blocked_count, 6)
        self.assertEqual(report.ready_for_human_semantic_review_count, 0)
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)
        self.assertTrue(validate_evidence_theorem_equivalence_report(report))

    def test_six_problem_report_requires_all_six(self):
        bs = tuple(binding(p) for p in OPEN_PROBLEM_IDS[:-1])
        with self.assertRaises(ValueError):
            evaluate_six_problem_equivalence("audit", bs, {p: () for p in OPEN_PROBLEM_IDS})

    def test_six_problem_report_rejects_wrong_attestation_keys(self):
        bs = tuple(binding(p) for p in OPEN_PROBLEM_IDS)
        with self.assertRaises(ValueError):
            evaluate_six_problem_equivalence("audit", bs, {})

    def test_report_digest_tampering_detected(self):
        from dataclasses import replace
        bs = tuple(binding(p) for p in OPEN_PROBLEM_IDS)
        report = evaluate_six_problem_equivalence("audit", bs, {p: () for p in OPEN_PROBLEM_IDS})
        with self.assertRaises(ValueError):
            validate_evidence_theorem_equivalence_report(replace(report, blocked_count=0))

    def test_report_rejects_proof_promotion(self):
        from dataclasses import replace
        bs = tuple(binding(p) for p in OPEN_PROBLEM_IDS)
        report = evaluate_six_problem_equivalence("audit", bs, {p: () for p in OPEN_PROBLEM_IDS})
        with self.assertRaises(ValueError):
            validate_evidence_theorem_equivalence_report(replace(report, proof_validity="PROVEN"))

    def test_report_requires_canonical_order(self):
        bs = tuple(binding(p) for p in reversed(OPEN_PROBLEM_IDS))
        with self.assertRaises(ValueError):
            evaluate_six_problem_equivalence("audit", bs, {p: () for p in OPEN_PROBLEM_IDS})


if __name__ == "__main__":
    unittest.main()
