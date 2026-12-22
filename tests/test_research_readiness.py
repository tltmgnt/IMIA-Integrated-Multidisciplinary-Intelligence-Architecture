import unittest
from dataclasses import replace
from types import SimpleNamespace as NS

from imia.research_readiness import (
    FinalReviewerDecision, ReadinessCaseInput, assess_research_readiness,
    validate_research_readiness_report,
)


class ResearchReadinessTests(unittest.TestCase):
    def setUp(self):
        self.benchmark_digest = "a" * 64
        self.reproduction_digest = "b" * 64
        self.case = ReadinessCaseInput(
            case_id="case-1", claim_id="claim-1",
            benchmark_result_sha256=self.benchmark_digest,
            reproduction_report_sha256=self.reproduction_digest,
            proof_integrity_decision="ELIGIBLE_FOR_FINAL_REVIEW",
            proof_validity="NOT_VERIFIED",
        )
        stage = NS(status="PASS", evidence_sha256="c" * 64)
        benchmark_case = NS(
            case_id="case-1", result_sha256=self.benchmark_digest,
            outcome="COMPLETED_WITH_EVIDENCE", safety_violations=(),
            stage_results=(stage,),
        )
        self.benchmark = NS(case_results=(benchmark_case,))
        self.reproduction = NS(
            report_sha256=self.reproduction_digest,
            assessments=(NS(case_id="case-1", status="REPRODUCED"),),
        )
        self.integrity = NS(
            claim_id="claim-1", decision="ELIGIBLE_FOR_FINAL_REVIEW",
            proof_validity="NOT_VERIFIED", claim_state_mutated=False,
        )
        self.reviews = (
            FinalReviewerDecision("rev-1", "case-1", "reviewer-A", "APPROVED",
                                  self.benchmark_digest, "Independent review complete."),
            FinalReviewerDecision("rev-2", "case-1", "reviewer-B", "APPROVED",
                                  self.benchmark_digest, "Independent review complete."),
        )

    def assess(self, **kwargs):
        values = dict(
            workflow_id="workflow-1", cases=(self.case,),
            benchmark_report=self.benchmark,
            reproduction_report=self.reproduction,
            proof_integrity_assessments=(self.integrity,),
            reviewer_decisions=self.reviews,
        )
        values.update(kwargs)
        return assess_research_readiness(**values)

    def test_complete_evidence_and_two_approvals_ready(self):
        report = self.assess()
        self.assertEqual(report.assessments[0].decision, "READY_FOR_REVIEW")
        self.assertEqual(report.ready_for_review_count, 1)
        validate_research_readiness_report(report)

    def test_missing_approval_blocks(self):
        report = self.assess(reviewer_decisions=self.reviews[:1])
        self.assertEqual(report.assessments[0].decision, "BLOCKED")

    def test_rejection_is_terminal_rejected(self):
        rejected = replace(self.reviews[0], decision="REJECTED")
        report = self.assess(reviewer_decisions=(rejected, self.reviews[1]))
        self.assertEqual(report.assessments[0].decision, "REJECTED")

    def test_inconclusive_blocks(self):
        inconclusive = replace(self.reviews[0], decision="INCONCLUSIVE")
        report = self.assess(reviewer_decisions=(inconclusive, self.reviews[1]))
        self.assertEqual(report.assessments[0].decision, "BLOCKED")

    def test_non_reproduced_case_blocks(self):
        reproduction = NS(
            report_sha256=self.reproduction_digest,
            assessments=(NS(case_id="case-1", status="NON_REPRODUCIBLE"),),
        )
        report = self.assess(reproduction_report=reproduction)
        self.assertEqual(report.assessments[0].decision, "BLOCKED")

    def test_integrity_gate_must_be_eligible(self):
        integrity = replace(self.integrity, decision="BLOCKED")
        report = self.assess(proof_integrity_assessments=(integrity,))
        self.assertEqual(report.assessments[0].decision, "BLOCKED")

    def test_proof_validity_cannot_be_promoted(self):
        case = replace(self.case, proof_validity="PROVED")
        report = self.assess(cases=(case,))
        self.assertEqual(report.assessments[0].decision, "BLOCKED")

    def test_reviewer_must_review_exact_artifact(self):
        bad = replace(self.reviews[0], reviewed_artifact_sha256="d" * 64)
        report = self.assess(reviewer_decisions=(bad, self.reviews[1]))
        self.assertEqual(report.assessments[0].decision, "BLOCKED")

    def test_report_tampering_detected(self):
        report = self.assess()
        tampered = replace(report, ready_for_review_count=0)
        with self.assertRaises(ValueError):
            validate_research_readiness_report(tampered)


if __name__ == "__main__":
    unittest.main()
