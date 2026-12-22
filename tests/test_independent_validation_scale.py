import unittest
from types import SimpleNamespace
from unittest.mock import patch
from imia.independent_validation_scale import (
    IndependentValidationCase, assess_independent_case, assess_validation_portfolio,
    validate_validation_portfolio,
)

def make_case(review="REVIEW_READY",repro="REPRODUCED",issues=()):
    discovery=SimpleNamespace(candidate_id="candidate-1",
        binding=SimpleNamespace(problem_id="riemann-hypothesis",statement_id="stmt-1",statement_version=1))
    assessment=SimpleNamespace(candidate_id="candidate-1",statement_id="stmt-1",statement_version=1,
        benchmark_result_sha256="a"*64,evidence_sha256="b"*64,review_status=review,
        reproduction_status=repro,unresolved_issues=tuple(issues))
    verification=SimpleNamespace(underlying_report=SimpleNamespace(assessments=(assessment,)),
        authenticated_reviewer_ids=("r1","r2"),authenticated_organizations=("org1","org2"),
        authenticated_runner_ids=("run1","run2"),authenticated_environment_ids=("env1","env2"))
    return IndependentValidationCase(discovery,verification,"a"*64,"b"*64)

class IndependentValidationScaleTests(unittest.TestCase):
    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_exactly_bound_independent_review_and_reproduction_pass(self,auth,discovery):
        r=assess_independent_case(make_case())
        self.assertEqual(r.decision,"INDEPENDENTLY_REVIEWED_AND_REPRODUCED")
        self.assertEqual(r.reviewer_count,2)
        self.assertEqual(r.environment_count,2)

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_rejected_review_blocks(self,auth,discovery):
        self.assertEqual(assess_independent_case(make_case("REJECTED")).decision,"REJECTED")

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_challenge_blocks(self,auth,discovery):
        self.assertEqual(assess_independent_case(make_case("CHALLENGED")).decision,"CHALLENGED")

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_insufficient_review_blocks(self,auth,discovery):
        self.assertEqual(assess_independent_case(make_case("INSUFFICIENT_INDEPENDENT_REVIEW")).decision,"BLOCKED_INSUFFICIENT_REVIEW")

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_missing_reproduction_blocks(self,auth,discovery):
        self.assertEqual(assess_independent_case(make_case(repro="INSUFFICIENT")).decision,"BLOCKED_INSUFFICIENT_REPRODUCTION")

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_unresolved_issues_prevent_clean_pass(self,auth,discovery):
        self.assertEqual(assess_independent_case(make_case(issues=("unresolved",))).decision,"REVIEW_READY_WITH_UNRESOLVED_ISSUES")

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_candidate_binding_mismatch_rejected(self,auth,discovery):
        c=make_case()
        c.discovery.binding=SimpleNamespace(problem_id="riemann-hypothesis",statement_id="other",statement_version=1)
        with self.assertRaises(ValueError): assess_independent_case(c)

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_evidence_binding_mismatch_rejected(self,auth,discovery):
        with self.assertRaises(ValueError): assess_independent_case(make_case(),)

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_two_cases_portfolio_requires_each_pass(self,auth,discovery):
        a=make_case(); b=make_case()
        b.discovery=SimpleNamespace(candidate_id="candidate-2",binding=a.discovery.binding)
        b.verification=SimpleNamespace(**{**a.verification.__dict__,"underlying_report":SimpleNamespace(assessments=(SimpleNamespace(**{**a.verification.underlying_report.assessments[0].__dict__,"candidate_id":"candidate-2"}),))})
        report=assess_validation_portfolio("portfolio",(a,b))
        self.assertEqual(report.candidate_count,2)
        self.assertEqual(report.reproduced_count,2)
        self.assertEqual(report.decision,"ALL_CANDIDATES_INDEPENDENTLY_REVIEWED_AND_REPRODUCED")

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_mixed_portfolio_stays_in_review(self,auth,discovery):
        a=make_case(); b=make_case("CHALLENGED")
        b.discovery=SimpleNamespace(candidate_id="candidate-2",binding=a.discovery.binding)
        b.verification=SimpleNamespace(**{**b.verification.__dict__,"underlying_report":SimpleNamespace(assessments=(SimpleNamespace(**{**b.verification.underlying_report.assessments[0].__dict__,"candidate_id":"candidate-2"}),))})
        report=assess_validation_portfolio("portfolio",(a,b))
        self.assertEqual(report.decision,"PORTFOLIO_REQUIRES_REVIEW")
        self.assertEqual(report.challenged_count,1)

    def test_duplicate_candidate_rejected(self):
        with patch("imia.independent_validation_scale.validate_evaluation"), patch("imia.independent_validation_scale.validate_authenticated_verification_report"):
            with self.assertRaises(ValueError): assess_validation_portfolio("portfolio",(make_case(),make_case()))

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_report_digest_tampering_detected(self,auth,discovery):
        report=assess_validation_portfolio("portfolio",(make_case(),))
        object.__setattr__(report,"decision","CLAIM_PROVED")
        with self.assertRaises(ValueError): validate_validation_portfolio(report)

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_report_preserves_unverified_proof_state(self,auth,discovery):
        report=assess_validation_portfolio("portfolio",(make_case(),))
        self.assertEqual(report.proof_validity,"NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)
        validate_validation_portfolio(report)

if __name__=="__main__": unittest.main()
