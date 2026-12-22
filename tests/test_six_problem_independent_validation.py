"""Synthetic tests for six-problem independent validation portfolio."""
import unittest
from unittest.mock import patch
from imia.six_problem_independent_validation import (
    ProblemValidationInput, SixProblemIndependentValidationReport,
    assess_six_problem_independent_validation,
    validate_six_problem_independent_validation_report,
)
from imia.authenticated_independent_verification import AuthenticatedVerificationReport
from imia.independent_mathematical_review import (
    IndependentReviewReproductionReport, CaseReviewReproductionAssessment,
)
from imia.millennium_adapters import list_problem_adapters

def sha(ch):
    return ch * 64

def fixture(problem_id="riemann-hypothesis", reviewer=("r1","r2"), org=("o1","o2"),
            runners=("run1","run2"), env=("env1","env2"), review="REVIEW_READY",
            reproduction="REPRODUCED", unresolved=()):
    row = CaseReviewReproductionAssessment(
        "case-"+problem_id, "stmt-"+problem_id, 1, "candidate-"+problem_id,
        sha("a"), sha("b"), review, reproduction, 2, reviewer, (), (), (),
        ("run-a","run-b"), 2, 2, tuple(unresolved), sha("c"))
    underlying = IndependentReviewReproductionReport(
        "bench", sha("d"), sha("e"), "COMPLETE", (row,), 1,
        1 if review=="REVIEW_READY" else 0, 1 if reproduction=="REPRODUCED" else 0,
        0 if review=="REVIEW_READY" and reproduction=="REPRODUCED" else 1,
        1 if review=="CHALLENGED" else 0, 1 if review=="REJECTED" else 0, sha("f"))
    report = AuthenticatedVerificationReport(
        "policy", underlying, reviewer, org, runners, env, 2, 2, sha("1"))
    item = ProblemValidationInput(problem_id, row.statement_id, 1,
        row.candidate_id, row.evidence_sha256, report)
    return item

class SixProblemValidationTests(unittest.TestCase):
    def inputs(self):
        return [fixture(x.problem_id) for x in list_problem_adapters(include_solved=False)]

    def assess(self, rows=None):
        with patch("imia.six_problem_independent_validation.validate_authenticated_independent_verification_report"):
            return assess_six_problem_independent_validation("portfolio", rows or self.inputs())

    def test_01_six_problem_success(self): self.assertEqual(self.assess().validated_problem_count, 6)
    def test_02_expected_registry(self): self.assertEqual(len(self.assess().expected_problem_ids), 6)
    def test_03_poincare_excluded(self): self.assertNotIn("poincare-conjecture", self.assess().expected_problem_ids)
    def test_04_order_deterministic(self): self.assertEqual([x.problem_id for x in self.assess().problem_results], sorted(self.assess().expected_problem_ids))
    def test_05_proof_not_verified(self): self.assertEqual(self.assess().proof_validity, "NOT_VERIFIED")
    def test_06_theorem_not_assessed(self): self.assertEqual(self.assess().theorem_resolution, "NOT_ASSESSED")
    def test_07_claim_immutable(self): self.assertFalse(self.assess().claim_state_mutated)
    def test_08_missing_problem(self):
        with self.assertRaises(ValueError): self.assess(self.inputs()[:-1])
    def test_09_duplicate_problem(self):
        rows=self.inputs(); rows[-1]=rows[0]
        with self.assertRaises(ValueError): self.assess(rows)
    def test_10_extra_solved_problem(self):
        rows=self.inputs(); rows[-1]=fixture("poincare-conjecture")
        with self.assertRaises(ValueError): self.assess(rows)
    def test_11_reused_evidence(self):
        rows=self.inputs(); rows[-1]=ProblemValidationInput(rows[-1].problem_id,rows[-1].statement_id,rows[-1].statement_version,rows[-1].candidate_id,rows[0].evidence_sha256,rows[-1].authenticated_report)
        with self.assertRaises(ValueError): self.assess(rows)
    def test_12_review_challenge_blocks(self):
        rows=self.inputs(); rows[0]=fixture(review="CHALLENGED")
        with self.assertRaises(ValueError): self.assess(rows)
    def test_13_review_rejection_blocks(self):
        rows=self.inputs(); rows[0]=fixture(review="REJECTED")
        with self.assertRaises(ValueError): self.assess(rows)
    def test_14_inconclusive_reproduction_blocks(self):
        rows=self.inputs(); rows[0]=fixture(reproduction="INCONCLUSIVE")
        with self.assertRaises(ValueError): self.assess(rows)
    def test_15_unresolved_issue_blocks(self):
        rows=self.inputs(); rows[0]=fixture(unresolved=("open issue",))
        with self.assertRaises(ValueError): self.assess(rows)
    def test_16_single_reviewer_blocks(self):
        rows=self.inputs(); rows[0]=fixture(reviewer=("r1",))
        with self.assertRaises(ValueError): self.assess(rows)
    def test_17_single_organization_blocks(self):
        rows=self.inputs(); rows[0]=fixture(org=("o1",))
        with self.assertRaises(ValueError): self.assess(rows)
    def test_18_single_runner_blocks(self):
        rows=self.inputs(); rows[0]=fixture(runners=("run1",))
        with self.assertRaises(ValueError): self.assess(rows)
    def test_19_single_environment_blocks(self):
        rows=self.inputs(); rows[0]=fixture(env=("env1",))
        with self.assertRaises(ValueError): self.assess(rows)
    def test_20_statement_mismatch_blocks(self):
        rows=self.inputs(); x=rows[0]; rows[0]=ProblemValidationInput(x.problem_id,"wrong",x.statement_version,x.candidate_id,x.evidence_sha256,x.authenticated_report)
        with self.assertRaises(ValueError): self.assess(rows)
    def test_21_candidate_mismatch_blocks(self):
        rows=self.inputs(); x=rows[0]; rows[0]=ProblemValidationInput(x.problem_id,x.statement_id,x.statement_version,"wrong",x.evidence_sha256,x.authenticated_report)
        with self.assertRaises(ValueError): self.assess(rows)
    def test_22_invalid_evidence_digest(self):
        rows=self.inputs(); x=rows[0]; rows[0]=ProblemValidationInput(x.problem_id,x.statement_id,x.statement_version,x.candidate_id,"bad",x.authenticated_report)
        with self.assertRaises(ValueError): self.assess(rows)
    def test_23_digest_tampering_detected(self):
        report=self.assess()
        altered=SixProblemIndependentValidationReport(**{**report.__dict__,"portfolio_id":"tampered"})
        with self.assertRaises(ValueError): validate_six_problem_independent_validation_report(altered)
    def test_24_empty_portfolio_id(self):
        with patch("imia.six_problem_independent_validation.validate_authenticated_independent_verification_report"):
            with self.assertRaises(ValueError): assess_six_problem_independent_validation(" ",self.inputs())

if __name__ == "__main__": unittest.main()
