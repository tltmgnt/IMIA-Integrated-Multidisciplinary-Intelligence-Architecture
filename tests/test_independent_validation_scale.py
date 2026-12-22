import unittest
from types import SimpleNamespace
from unittest.mock import patch
from imia.independent_validation_scale import IndependentValidationCase, assess_independent_case, assess_validation_portfolio, validate_validation_portfolio

def make_case(candidate="candidate-1",review="REVIEW_READY",repro="REPRODUCED",issues=(),statement="stmt-1",evidence="b"*64):
    binding=SimpleNamespace(problem_id="riemann-hypothesis",statement_id=statement,statement_version=1)
    discovery=SimpleNamespace(candidate_id=candidate,binding=binding)
    assessment=SimpleNamespace(candidate_id=candidate,statement_id=statement,statement_version=1,benchmark_result_sha256="a"*64,evidence_sha256="b"*64,review_status=review,reproduction_status=repro,unresolved_issues=tuple(issues))
    verification=SimpleNamespace(underlying_report=SimpleNamespace(assessments=(assessment,)),authenticated_reviewer_ids=("r1","r2"),authenticated_organizations=("org1","org2"),authenticated_runner_ids=("run1","run2"),authenticated_environment_ids=("env1","env2"))
    return IndependentValidationCase(discovery,verification,"a"*64,evidence)

class IndependentValidationScaleTests(unittest.TestCase):
    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_exactly_bound_independent_review_and_reproduction_pass(self,auth,discovery):
        r=assess_independent_case(make_case())
        self.assertEqual(r.decision,"INDEPENDENTLY_REVIEWED_AND_REPRODUCED")
        self.assertEqual(r.reviewer_count,2); self.assertEqual(r.environment_count,2)

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_rejected_review_blocks(self,auth,discovery):
        self.assertEqual(assess_independent_case(make_case(review="REJECTED")).decision,"REJECTED")

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_challenge_blocks(self,auth,discovery):
        self.assertEqual(assess_independent_case(make_case(review="CHALLENGED")).decision,"CHALLENGED")

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_insufficient_review_blocks(self,auth,discovery):
        self.assertEqual(assess_independent_case(make_case(review="INSUFFICIENT_INDEPENDENT_REVIEW")).decision,"BLOCKED_INSUFFICIENT_REVIEW")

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
    def test_statement_binding_mismatch_rejected(self,auth,discovery):
        with self.assertRaises(ValueError): assess_independent_case(make_case(statement="different"))

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_evidence_digest_mismatch_rejected(self,auth,discovery):
        with self.assertRaises(ValueError): assess_independent_case(make_case(evidence="c"*64))

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_two_candidate_portfolio_passes_only_when_both_pass(self,auth,discovery):
        r=assess_validation_portfolio("portfolio",(make_case(),make_case(candidate="candidate-2")))
        self.assertEqual(r.candidate_count,2); self.assertEqual(r.reproduced_count,2)
        self.assertEqual(r.decision,"ALL_CANDIDATES_INDEPENDENTLY_REVIEWED_AND_REPRODUCED")

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_mixed_portfolio_stays_in_review(self,auth,discovery):
        r=assess_validation_portfolio("portfolio",(make_case(),make_case(candidate="candidate-2",review="CHALLENGED")))
        self.assertEqual(r.decision,"PORTFOLIO_REQUIRES_REVIEW"); self.assertEqual(r.challenged_count,1)

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_duplicate_candidate_rejected(self,auth,discovery):
        with self.assertRaises(ValueError): assess_validation_portfolio("portfolio",(make_case(),make_case()))

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_report_digest_tampering_detected(self,auth,discovery):
        r=assess_validation_portfolio("portfolio",(make_case(),)); object.__setattr__(r,"decision","CLAIM_PROVED")
        with self.assertRaises(ValueError): validate_validation_portfolio(r)

    @patch("imia.independent_validation_scale.validate_evaluation")
    @patch("imia.independent_validation_scale.validate_authenticated_verification_report")
    def test_report_preserves_unverified_proof_state(self,auth,discovery):
        r=assess_validation_portfolio("portfolio",(make_case(),))
        self.assertEqual(r.proof_validity,"NOT_VERIFIED"); self.assertEqual(r.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(r.claim_state_mutated); validate_validation_portfolio(r)

if __name__=="__main__": unittest.main()
