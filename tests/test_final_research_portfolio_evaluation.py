"""Synthetic final six-problem portfolio evaluation tests."""
import unittest
from dataclasses import replace
from unittest.mock import patch
from imia.final_research_portfolio_evaluation import (
    evaluate_final_research_portfolio, validate_final_research_portfolio_report,
    FinalResearchPortfolioReport, ProblemPortfolioDecision,
)
from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS
from imia.millennium_final_system_evaluation import MillenniumFinalEvaluationReport, ProblemFinalAssessment
from imia.six_problem_independent_validation import SixProblemIndependentValidationReport, ProblemValidationResult
from imia.gap_closure_benchmark import GapClosureBenchmarkReport

def sha(c): return c*64

def fixtures():
    finals=[]
    independent=[]
    gaps=[]
    for i,p in enumerate(OPEN_PROBLEM_IDS):
        finals.append(ProblemFinalAssessment(p,"READY_FOR_EXTERNAL_HUMAN_REVIEW",1,1,1,0,0,1,1,1,0,0,
            "READY_FOR_FINAL_HUMAN_DECISION","PORTFOLIO_REPRODUCED_INDEPENDENTLY_REQUIRES_FINAL_PROOF_REVIEW",
            2,2,(),"ELIGIBLE_FOR_FINAL_HUMAN_MATHEMATICAL_REVIEW",sha("a")))
        independent.append(ProblemValidationResult(p,"stmt-"+p,1,"cand-"+p,sha(str(i+1)),sha("b"),1,
            ("r1","r2"),("org1","org2"),("run1","run2"),("env1","env2"),
            "INDEPENDENT_VALIDATION_CONFIRMED_REQUIRES_FINAL_PROOF_REVIEW",sha("c")))
        gaps.append(GapClosureBenchmarkReport("bench-"+p,p,"stmt-"+p,1,sha("d"),sha("e"),sha("0"),sha("1"),
            1,1,1,0,0,0,(), "VERIFIED_GAP_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_PROOF_REVIEW",sha("f")))
    final=MillenniumFinalEvaluationReport("final",sha("1"),sha("2"),sha("3"),tuple(finals),
        OPEN_PROBLEM_IDS,OPEN_PROBLEM_IDS,(),6,0,"SIX_PROBLEM_PORTFOLIO_ELIGIBLE_FOR_FINAL_HUMAN_REVIEW",sha("4"))
    iv=SixProblemIndependentValidationReport("iv",tuple(independent),OPEN_PROBLEM_IDS,6,0,0,0,
        "SIX_PROBLEM_INDEPENDENT_VALIDATION_CONFIRMED_REQUIRES_FINAL_PROOF_REVIEW",sha("5"))
    return final,iv,gaps

class FinalPortfolioTests(unittest.TestCase):
    def evaluate(self, gaps=None):
        f,i,g=fixtures()
        with patch("imia.final_research_portfolio_evaluation.validate_millennium_final_evaluation"), patch(
            "imia.final_research_portfolio_evaluation.validate_six_problem_independent_validation_report"), patch(
            "imia.final_research_portfolio_evaluation.validate_gap_closure_benchmark_report"):
            return evaluate_final_research_portfolio("portfolio",f,i,g if gaps is None else gaps)
    def test_01_all_six_ready(self): self.assertEqual(self.evaluate().review_ready_problem_count,6)
    def test_02_six_problem_registry(self): self.assertEqual(len(self.evaluate().expected_problem_ids),6)
    def test_03_poincare_excluded(self): self.assertNotIn("poincare-conjecture",self.evaluate().expected_problem_ids)
    def test_04_all_covered(self): self.assertFalse(self.evaluate().missing_problem_ids)
    def test_05_positive_is_review_only(self): self.assertIn("FINAL_EXTERNAL",self.evaluate().decision)
    def test_06_proof_not_verified(self): self.assertEqual(self.evaluate().proof_validity,"NOT_VERIFIED")
    def test_07_theorem_not_assessed(self): self.assertEqual(self.evaluate().theorem_resolution,"NOT_ASSESSED")
    def test_08_claim_not_mutated(self): self.assertFalse(self.evaluate().claim_state_mutated)
    def test_09_missing_gap_report(self):
        with self.assertRaises(ValueError): self.evaluate(fixtures()[2][:-1])
    def test_10_duplicate_gap_report(self):
        g=fixtures()[2]; g[-1]=g[0]
        with self.assertRaises(ValueError): self.evaluate(g)
    def test_11_unresolved_gap_blocks(self):
        g=fixtures()[2]; g[0]=replace(g[0],unresolved_gap_count=1)
        with patch("imia.final_research_portfolio_evaluation.validate_millennium_final_evaluation"), patch(
            "imia.final_research_portfolio_evaluation.validate_six_problem_independent_validation_report"), patch(
            "imia.final_research_portfolio_evaluation.validate_gap_closure_benchmark_report"):
            r=evaluate_final_research_portfolio("p",fixtures()[0],fixtures()[1],g)
        self.assertEqual(r.review_ready_problem_count,5)
    def test_12_unsupported_closure_blocks(self):
        g=fixtures()[2]; g[0]=replace(g[0],unsupported_disappearance_count=1)
        with patch("imia.final_research_portfolio_evaluation.validate_millennium_final_evaluation"), patch(
            "imia.final_research_portfolio_evaluation.validate_six_problem_independent_validation_report"), patch(
            "imia.final_research_portfolio_evaluation.validate_gap_closure_benchmark_report"):
            r=evaluate_final_research_portfolio("p",fixtures()[0],fixtures()[1],g)
        self.assertEqual(r.review_ready_problem_count,5)
    def test_13_statement_mismatch_blocks(self):
        g=fixtures()[2]; g[0]=replace(g[0],statement_id="wrong")
        with patch("imia.final_research_portfolio_evaluation.validate_millennium_final_evaluation"), patch(
            "imia.final_research_portfolio_evaluation.validate_six_problem_independent_validation_report"), patch(
            "imia.final_research_portfolio_evaluation.validate_gap_closure_benchmark_report"):
            r=evaluate_final_research_portfolio("p",fixtures()[0],fixtures()[1],g)
        self.assertEqual(r.review_ready_problem_count,5)
    def test_14_final_eval_blocker_propagates(self):
        f,i,g=fixtures(); x=f.assessments[0]; f=replace(f,assessments=(replace(x,decision="BLOCKED_OR_INCOMPLETE",blockers=("missing",)),)+f.assessments[1:])
        with patch("imia.final_research_portfolio_evaluation.validate_millennium_final_evaluation"), patch(
            "imia.final_research_portfolio_evaluation.validate_six_problem_independent_validation_report"), patch(
            "imia.final_research_portfolio_evaluation.validate_gap_closure_benchmark_report"):
            r=evaluate_final_research_portfolio("p",f,i,g)
        self.assertEqual(r.review_ready_problem_count,5)
    def test_15_invalid_portfolio_id(self):
        f,i,g=fixtures()
        with patch("imia.final_research_portfolio_evaluation.validate_millennium_final_evaluation"), patch(
            "imia.final_research_portfolio_evaluation.validate_six_problem_independent_validation_report"), patch(
            "imia.final_research_portfolio_evaluation.validate_gap_closure_benchmark_report"):
            with self.assertRaises(ValueError): evaluate_final_research_portfolio(" ",f,i,g)
    def test_16_digest_tamper_detected(self):
        r=self.evaluate(); changed=replace(r,portfolio_id="tampered")
        with self.assertRaises(ValueError): validate_final_research_portfolio_report(changed)
    def test_17_aggregate_counts(self): self.assertEqual(self.evaluate().total_verified_gap_evidence_count,6)
    def test_18_deterministic_order(self): self.assertEqual(tuple(x.problem_id for x in self.evaluate().problem_decisions),OPEN_PROBLEM_IDS)
    def test_19_negative_count_rejected(self):
        r=self.evaluate(); x=replace(r.problem_decisions[0],unresolved_gap_count=-1)
        with self.assertRaises(ValueError): validate_final_research_portfolio_report(replace(r,problem_decisions=(x,)+r.problem_decisions[1:]))
    def test_20_empty_gap_set_count_can_be_zero(self):
        g=fixtures()[2]; g[0]=replace(g[0],unresolved_gap_count=0,verified_closure_count=0)
        with patch("imia.final_research_portfolio_evaluation.validate_millennium_final_evaluation"), patch(
            "imia.final_research_portfolio_evaluation.validate_six_problem_independent_validation_report"), patch(
            "imia.final_research_portfolio_evaluation.validate_gap_closure_benchmark_report"):
            r=evaluate_final_research_portfolio("p",fixtures()[0],fixtures()[1],g)
        self.assertEqual(r.review_ready_problem_count,6)

if __name__ == "__main__": unittest.main()
