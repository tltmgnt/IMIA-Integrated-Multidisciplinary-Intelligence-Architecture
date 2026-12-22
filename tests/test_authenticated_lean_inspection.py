"""Synthetic tests for authenticated Lean inspection provenance."""
import hashlib
import unittest
from dataclasses import replace

from imia.authenticated_lean_inspection import (
    InspectionEvidenceRegistry, append_inspection_evidence,
    assess_authenticated_inspection, build_inspection_request,
    sign_inspection_envelope, validate_inspection_assessment,
)
from imia.lean_native_semantic_verification import (
    LeanSemanticPolicy, seal_lean_native_inspection,
)

NOW = "2026-12-22T12:00:00Z"
KEY = b"k" * 32
SHA = lambda value: hashlib.sha256(value.encode()).hexdigest()


def fixture():
    policy = LeanSemanticPolicy(
        problem_id="RH", statement_id="RH-main", statement_version=1,
        statement_sha256=SHA("statement"), declaration_name="Riemann.main",
        expected_declaration_type="TheoremType", allowed_axioms=(),
        required_imports=("Mathlib",), forbidden_imports=("Unsafe",),
        expected_source_sha256=SHA("source"),
        expected_project_manifest_sha256=SHA("project"),
        expected_kernel_binary_sha256=SHA("kernel"),
        expected_lean_version="Lean 4.12.0", expected_kernel_version="LeanKernel 4.12.0",
    )
    request = build_inspection_request(
        policy, inspection_id="inspection-1", nonce="nonce-1",
        invocation_sha256=SHA("lake env lean Inspect.lean"),
        requested_at_utc="2026-12-22T11:59:00Z",
    )
    report = seal_lean_native_inspection(
        inspection_id=request.inspection_id, problem_id="RH", statement_id="RH-main",
        statement_version=1, statement_sha256=SHA("statement"),
        source_sha256=SHA("source"), declaration_name="Riemann.main",
        declaration_type="TheoremType", axiom_dependencies=(),
        transitive_imports=("Mathlib",), unresolved_dependencies=(),
        lean_version="Lean 4.12.0", kernel_version="LeanKernel 4.12.0",
        kernel_binary_sha256=SHA("kernel"), project_manifest_sha256=SHA("project"),
        environment_sha256=SHA("environment"), runner_id="runner-A",
        runner_attestation_sha256=SHA("runner-attestation"), exit_code=0,
    )
    fields = dict(
        inspection_id=request.inspection_id, nonce=request.nonce,
        request_sha256=__import__("imia.authenticated_lean_inspection", fromlist=["request_digest"]).request_digest(request),
        policy_sha256=request.policy_sha256, problem_id=request.problem_id,
        statement_id=request.statement_id, statement_version=request.statement_version,
        statement_sha256=request.statement_sha256, source_sha256=request.source_sha256,
        project_manifest_sha256=request.project_manifest_sha256,
        kernel_binary_sha256=request.kernel_binary_sha256, lean_version=request.lean_version,
        kernel_version=request.kernel_version, invocation_sha256=request.invocation_sha256,
        adapter_id="lean-inspector-v1", runner_id="runner-A",
        environment_sha256=SHA("environment"), started_at_utc="2026-12-22T11:59:10Z",
        completed_at_utc="2026-12-22T11:59:20Z", exit_code=0,
        report_sha256=report.report_sha256, stdout_sha256=SHA("stdout"),
        stderr_sha256=SHA("stderr"), key_id="runner-key",
    )
    envelope = sign_inspection_envelope(fields, KEY)
    return policy, request, report, envelope


class AuthenticatedLeanInspectionTests(unittest.TestCase):
    def assess(self, request, report, envelope, policy):
        return assess_authenticated_inspection(
            request, envelope, report, policy, trusted_keys={"runner-key": KEY},
            now_utc=NOW,
        )

    def test_valid_attested_inspection(self):
        p, q, r, e = fixture()
        result = self.assess(q, r, e, p)
        self.assertEqual(result.status, "AUTHENTICATED_INSPECTION_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_REVIEW")
        self.assertTrue(result.authenticated)
        validate_inspection_assessment(result)

    def test_request_digest_mismatch(self):
        p, q, r, e = fixture()
        result = self.assess(q, r, replace(e, request_sha256=SHA("other")), p)
        self.assertIn("REQUEST_DIGEST_MISMATCH", result.blockers)

    def test_nonce_mismatch(self):
        p, q, r, e = fixture()
        result = self.assess(replace(q, nonce="other"), r, e, p)
        self.assertTrue(any(x.startswith("REQUEST_BINDING_MISMATCH:nonce") for x in result.blockers))

    def test_source_binding_mismatch(self):
        p, q, r, e = fixture()
        result = self.assess(q, r, replace(e, source_sha256=SHA("other")), p)
        self.assertIn("REQUEST_BINDING_MISMATCH:source_sha256", result.blockers)

    def test_report_digest_mismatch(self):
        p, q, r, e = fixture()
        result = self.assess(q, r, replace(e, report_sha256=SHA("other")), p)
        self.assertIn("REPORT_DIGEST_MISMATCH", result.blockers)

    def test_native_report_runner_mismatch(self):
        p, q, r, e = fixture()
        result = self.assess(q, r, replace(e, runner_id="runner-B"), p)
        self.assertIn("NATIVE_REPORT_BINDING_MISMATCH", result.blockers)

    def test_signature_tampering(self):
        p, q, r, e = fixture()
        result = self.assess(q, r, replace(e, signature_hmac_sha256=SHA("tampered")), p)
        self.assertFalse(result.authenticated)
        self.assertEqual(result.status, "UNAUTHENTICATED")

    def test_unknown_key(self):
        p, q, r, e = fixture()
        result = assess_authenticated_inspection(q, e, r, p, trusted_keys={},
                                                  now_utc=NOW)
        self.assertIn("TRUSTED_KEY_UNAVAILABLE", result.blockers)

    def test_short_signing_key_rejected(self):
        p, q, r, e = fixture()
        with self.assertRaises(ValueError):
            sign_inspection_envelope(e.unsigned_payload(), b"short")

    def test_nonzero_exit_blocked(self):
        p, q, r, e = fixture()
        result = self.assess(q, r, replace(e, exit_code=2), p)
        self.assertIn("INSPECTION_EXIT_NONZERO", result.blockers)

    def test_future_timestamp_blocked(self):
        p, q, r, e = fixture()
        future = replace(e, started_at_utc="2026-12-23T11:59:10Z",
                         completed_at_utc="2026-12-23T11:59:20Z")
        # Re-sign the modified envelope fields to isolate timestamp validation.
        fields = future.unsigned_payload()
        fields.pop("schema")
        fields.pop("signature_hmac_sha256", None)
        signed = sign_inspection_envelope(fields, KEY)
        result = self.assess(q, r, signed, p)
        self.assertIn("EXECUTION_TIMESTAMP_IN_FUTURE", result.blockers)

    def test_expired_envelope_blocked(self):
        p, q, r, e = fixture()
        old = e.unsigned_payload()
        old["completed_at_utc"] = "2026-12-20T11:59:20Z"
        old.pop("schema")
        signed = sign_inspection_envelope(old, KEY)
        result = self.assess(q, r, signed, p)
        self.assertIn("INSPECTION_ENVELOPE_EXPIRED", result.blockers)

    def test_completion_before_start_rejected(self):
        p, q, r, e = fixture()
        with self.assertRaises(ValueError):
            replace(e, completed_at_utc="2026-12-22T11:58:00Z").validate()

    def test_registry_records_and_rejects_replay(self):
        p, q, r, e = fixture()
        assessment = self.assess(q, r, e, p)
        registry = append_inspection_evidence(InspectionEvidenceRegistry(), e, assessment)
        self.assertEqual(len(registry.envelopes), 1)
        with self.assertRaises(ValueError):
            append_inspection_evidence(registry, e, assessment)

    def test_failed_assessment_cannot_be_recorded(self):
        p, q, r, e = fixture()
        failed = self.assess(q, r, replace(e, exit_code=1), p)
        with self.assertRaises(ValueError):
            append_inspection_evidence(InspectionEvidenceRegistry(), e, failed)

    def test_semantic_policy_blocker_propagates(self):
        p, q, r, e = fixture()
        bad_report = replace(r, declaration_type="DifferentType", report_sha256="0" * 64)
        # Reseal with a valid digest but deliberately nonconforming declaration type.
        from imia.lean_native_semantic_verification import seal_lean_native_inspection
        bad_report = seal_lean_native_inspection(
            inspection_id=r.inspection_id, problem_id=r.problem_id,
            statement_id=r.statement_id, statement_version=r.statement_version,
            statement_sha256=r.statement_sha256, source_sha256=r.source_sha256,
            declaration_name=r.declaration_name, declaration_type="DifferentType",
            axiom_dependencies=r.axiom_dependencies, transitive_imports=r.transitive_imports,
            unresolved_dependencies=r.unresolved_dependencies, lean_version=r.lean_version,
            kernel_version=r.kernel_version, kernel_binary_sha256=r.kernel_binary_sha256,
            project_manifest_sha256=r.project_manifest_sha256,
            environment_sha256=r.environment_sha256, runner_id=r.runner_id,
            runner_attestation_sha256=r.runner_attestation_sha256, exit_code=0,
        )
        fields = e.unsigned_payload()
        fields.pop("schema")
        fields.pop("signature_hmac_sha256")
        fields["report_sha256"] = bad_report.report_sha256
        signed = sign_inspection_envelope(fields, KEY)
        result = self.assess(q, bad_report, signed, p)
        self.assertIn("LEAN_SEMANTIC_POLICY_BLOCKED", result.blockers)

    def test_proof_state_never_promoted(self):
        p, q, r, e = fixture()
        result = self.assess(q, r, e, p)
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")
        self.assertEqual(result.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(result.claim_state_mutated)


if __name__ == "__main__":
    unittest.main()
