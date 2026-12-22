"""Synthetic tests for the external proof audit gate."""
import unittest
from dataclasses import replace

from imia.external_proof_audit import (
    assess_external_proof_audits, create_external_proof_audit,
    validate_external_audit_report,
)
from imia.integrated_proof_acceptance import (
    IntegratedAcceptanceAssessment, IntegratedAcceptanceReport,
)

D = "a" * 64
S = "b" * 64
SRC = "c" * 64
E = "d" * 64


def acceptance(decision="ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW"):
    item = IntegratedAcceptanceAssessment(
        case_id="case-1", claim_id="claim-1", candidate_id="candidate-1",
        decision=decision, blockers=(), evidence_digests=(("statement_sha256", S), ("source_sha256", SRC)),
        supporting_reviewers=("r1", "r2"),
    )
    from imia.external_proof_audit import _digest
    item = replace(item, assessment_sha256=_digest({
        **item.__dict__, "assessment_sha256": ""
    }))
    report = IntegratedAcceptanceReport(
        workflow_id="integrated-1", assessments=(item,), case_count=1,
        eligible_count=1 if decision.startswith("ELIGIBLE") else 0,
        blocked_count=1 if decision == "BLOCKED" else 0,
        rejected_count=1 if decision == "REJECTED" else 0,
        report_sha256="",
    )
    payload = {
        "workflow_id": report.workflow_id,
        "assessments": [item.__dict__],
        "case_count": report.case_count, "eligible_count": report.eligible_count,
        "blocked_count": report.blocked_count, "rejected_count": report.rejected_count,
        "proof_validity": "NOT_VERIFIED", "claim_state_mutated": False,
    }
    return replace(report, report_sha256=_digest(payload))


def audit(report, **overrides):
    values = dict(
        audit_id="audit-1", case_id="case-1", claim_id="claim-1",
        candidate_id="candidate-1", statement_id="stmt-1",
        statement_version=1, statement_sha256=S, source_sha256=SRC,
        acceptance_report_sha256=report.report_sha256,
        auditor_id="external-auditor", auditor_organization="External Lab",
        audit_scope="Proof artifact and assumptions audit",
        decision="ACCEPT", findings=(), audit_evidence_sha256=E,
        auditor_attestation_sha256=D,
    )
    values.update(overrides)
    return create_external_proof_audit(**values)


class ExternalProofAuditTests(unittest.TestCase):
    def test_acceptance_requires_exact_upstream_binding(self):
        report = acceptance()
        result = assess_external_proof_audits("audit-flow", report, (audit(report),))
        self.assertEqual(result.accepted_count, 1)
        validate_external_audit_report(result)

    def test_missing_external_audit_blocks(self):
        result = assess_external_proof_audits("flow", acceptance(), ())
        self.assertEqual(result.blocked_count, 1)

    def test_noneligible_upstream_case_cannot_be_audited_through(self):
        result = assess_external_proof_audits("flow", acceptance("BLOCKED"), ())
        self.assertEqual(result.blocked_count, 1)

    def test_rejection_is_preserved(self):
        report = acceptance()
        record = audit(report, decision="REJECT", findings=("Invalid inference",))
        result = assess_external_proof_audits("flow", report, (record,))
        self.assertEqual(result.rejected_count, 1)

    def test_request_changes_blocks(self):
        report = acceptance()
        record = audit(report, decision="REQUEST_CHANGES", findings=("Missing lemma",))
        result = assess_external_proof_audits("flow", report, (record,))
        self.assertEqual(result.blocked_count, 1)

    def test_wrong_acceptance_digest_blocks(self):
        report = acceptance()
        record = audit(report, acceptance_report_sha256=D)
        result = assess_external_proof_audits("flow", report, (record,))
        self.assertEqual(result.blocked_count, 1)

    def test_wrong_candidate_binding_blocks(self):
        report = acceptance()
        record = audit(report, candidate_id="other")
        result = assess_external_proof_audits("flow", report, (record,))
        self.assertEqual(result.blocked_count, 1)

    def test_duplicate_audit_ids_rejected(self):
        report = acceptance()
        record = audit(report)
        with self.assertRaises(ValueError):
            assess_external_proof_audits("flow", report, (record, replace(record, case_id="case-2")))

    def test_audit_tampering_rejected(self):
        report = acceptance()
        record = audit(report)
        with self.assertRaises(ValueError):
            assess_external_proof_audits("flow", report, (replace(record, auditor_id="tampered"),))

    def test_report_digest_tampering_rejected(self):
        report = acceptance()
        result = assess_external_proof_audits("flow", report, (audit(report),))
        with self.assertRaises(ValueError):
            validate_external_audit_report(replace(result, accepted_count=0))

    def test_positive_result_never_claims_proof_validity(self):
        report = acceptance()
        result = assess_external_proof_audits("flow", report, (audit(report),))
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")
        self.assertEqual(result.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(result.claim_state_mutated)

    def test_external_auditor_identity_is_recorded_not_authenticated(self):
        report = acceptance()
        record = audit(report, auditor_id="asserted-person")
        result = assess_external_proof_audits("flow", report, (record,))
        self.assertEqual(result.assessments[0].auditor_organization, "External Lab")


if __name__ == "__main__":
    unittest.main()
