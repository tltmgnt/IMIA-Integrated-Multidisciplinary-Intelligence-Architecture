import unittest
from dataclasses import replace

from imia.research_evaluation import (
    CriterionEvidence, ExternalReview, FormalStatementArtifact,
    assess_external_reviews, build_evaluation_plan, evaluate_research_evidence,
    validate_evaluation_plan, validate_research_evaluation_report,
)

SHA = "a" * 64


def make_plan(problem_id="riemann-hypothesis", status="NOT_FORMALIZED"):
    statement = FormalStatementArtifact(
        statement_id="statement-1", source_reference="https://example.org/source",
        source_sha256=SHA, statement_text_sha256="b" * 64,
        formalization_status=status,
    )
    return build_evaluation_plan(problem_id, plan_id="plan-1", statement_artifact=statement)


def complete_submissions(plan):
    return [CriterionEvidence(
        criterion_id=item.criterion_id, status="PASS",
        artifact_sha256=SHA, provenance_reference="artifact://evidence/" + item.criterion_id,
        method_description="Recorded synthetic evidence fixture.",
    ) for item in plan.criteria]


class ResearchEvaluationTests(unittest.TestCase):
    def test_plan_covers_every_registered_track_and_evidence_requirement(self):
        plan = make_plan()
        self.assertEqual(len(plan.criteria), 10)
        self.assertTrue(any(item.category == "RESEARCH_TRACK" for item in plan.criteria))
        self.assertTrue(any(item.category == "EVIDENCE_REQUIREMENT" for item in plan.criteria))
        validate_evaluation_plan(plan)

    def test_statement_provenance_is_required(self):
        with self.assertRaises(ValueError):
            build_evaluation_plan("riemann-hypothesis", plan_id="p",
                statement_artifact=FormalStatementArtifact(
                    "s", "", SHA, "b" * 64))

    def test_kernel_checked_statement_requires_formal_source_and_execution(self):
        with self.assertRaises(ValueError):
            make_plan(status="KERNEL_CHECKED")
        artifact = FormalStatementArtifact(
            "s", "https://example.org", SHA, "b" * 64,
            "KERNEL_CHECKED", "c" * 64, "d" * 64,
        )
        plan = build_evaluation_plan("riemann-hypothesis", plan_id="p", statement_artifact=artifact)
        self.assertEqual(plan.statement_artifact.formalization_status, "KERNEL_CHECKED")

    def test_missing_evidence_blocks_external_review(self):
        plan = make_plan()
        report = evaluate_research_evidence(plan, [])
        self.assertEqual(report.decision, "BLOCKED")
        self.assertEqual(report.blocked_count, len(plan.criteria))
        validate_research_evaluation_report(report)

    def test_complete_evidence_is_ready_for_external_review_not_proof(self):
        plan = make_plan()
        report = evaluate_research_evidence(plan, complete_submissions(plan))
        self.assertEqual(report.decision, "READY_FOR_EXTERNAL_REVIEW")
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertFalse(report.claim_state_mutated)
        validate_research_evaluation_report(report)

    def test_unknown_or_duplicate_criteria_rejected(self):
        plan = make_plan()
        with self.assertRaises(ValueError):
            evaluate_research_evidence(plan, [CriterionEvidence("unknown", "PASS", SHA, "x", "m")])
        duplicate = complete_submissions(plan)
        duplicate.append(duplicate[0])
        with self.assertRaises(ValueError):
            evaluate_research_evidence(plan, duplicate)

    def test_fail_evidence_rejects_evaluation(self):
        plan = make_plan()
        submissions = complete_submissions(plan)
        submissions[0] = replace(submissions[0], status="FAIL", rationale="Counterexample found.")
        report = evaluate_research_evidence(plan, submissions)
        self.assertEqual(report.decision, "REJECTED")
        self.assertEqual(report.failed_count, 1)

    def test_plan_and_report_tampering_detected(self):
        plan = make_plan()
        with self.assertRaises(ValueError):
            validate_evaluation_plan(replace(plan, problem_status="SOLVED"))
        report = evaluate_research_evidence(plan, complete_submissions(plan))
        with self.assertRaises(ValueError):
            validate_research_evaluation_report(replace(report, passed_count=0))

    def test_two_supporting_distinct_organizations_record_review(self):
        plan = make_plan()
        report = evaluate_research_evidence(plan, complete_submissions(plan))
        reviews = [
            ExternalReview("r1", plan.plan_id, report.report_sha256, "reviewer-1",
                           "University A", "SUPPORT", "methodology and provenance", "Reviewed fixture."),
            ExternalReview("r2", plan.plan_id, report.report_sha256, "reviewer-2",
                           "Institute B", "SUPPORT", "formalization and reproducibility", "Reviewed fixture."),
        ]
        assessment = assess_external_reviews(report, reviews)
        self.assertEqual(assessment.decision, "EXTERNAL_REVIEW_RECORDED")
        self.assertEqual(assessment.distinct_organization_count, 2)
        self.assertIn("unauthenticated", assessment.limitations[0])
        self.assertEqual(assessment.proof_validity, "NOT_VERIFIED")

    def test_same_organization_does_not_satisfy_independence_threshold(self):
        plan = make_plan()
        report = evaluate_research_evidence(plan, complete_submissions(plan))
        reviews = [
            ExternalReview("r1", plan.plan_id, report.report_sha256, "a",
                           "Same Lab", "SUPPORT", "scope", "review"),
            ExternalReview("r2", plan.plan_id, report.report_sha256, "b",
                           "Same Lab", "SUPPORT", "scope", "review"),
        ]
        self.assertEqual(assess_external_reviews(report, reviews).decision, "REVIEW_INCOMPLETE")

    def test_challenge_blocks_positive_external_review(self):
        plan = make_plan()
        report = evaluate_research_evidence(plan, complete_submissions(plan))
        reviews = [
            ExternalReview("r1", plan.plan_id, report.report_sha256, "a",
                           "Lab A", "SUPPORT", "scope", "review"),
            ExternalReview("r2", plan.plan_id, report.report_sha256, "b",
                           "Lab B", "CHALLENGE", "scope", "identified gap"),
        ]
        self.assertEqual(assess_external_reviews(report, reviews).decision, "CHALLENGED")

    def test_solved_poincare_remains_solved_in_evaluation(self):
        plan = make_plan(problem_id="poincare-conjecture")
        report = evaluate_research_evidence(plan, complete_submissions(plan))
        self.assertEqual(report.problem_status, "SOLVED")
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")


if __name__ == "__main__":
    unittest.main()
