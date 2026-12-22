"""Synthetic tests for continuous research feedback and gap prioritization."""
import hashlib
import unittest
from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS
from imia.continuous_research_feedback_206 import (
    ResearchGap, ResearchEvidence, prioritize_research_gaps,
    evaluate_gap_feedback, build_research_feedback_report,
    build_six_problem_feedback_portfolio,
)

def sha(s): return hashlib.sha256(s.encode()).hexdigest()

class FeedbackTests(unittest.TestCase):
    def setUp(self):
        self.problem=OPEN_PROBLEM_IDS[0]
        self.gap=ResearchGap("g1",self.problem,"PROOF_OBLIGATION","Missing lemma derivation","obl-1",.9,.8,.9,.6,.8,.4)
        self.ev=ResearchEvidence("e1","g1",self.problem,sha("artifact"),"INDEPENDENTLY_VERIFIED","independent replay","reviewer-1","org-1")
    def test_priority_is_deterministic(self):
        self.assertEqual(prioritize_research_gaps((self.gap,)),prioritize_research_gaps((self.gap,)))
    def test_higher_severity_ranks_first(self):
        low=ResearchGap("g2",self.problem,"EVIDENCE","Low urgency","obl-2",.1,.1,.1,.1,.1,.2)
        self.assertEqual(prioritize_research_gaps((low,self.gap,))[0].gap_id,"g1")
    def test_dependency_centrality_affects_score(self):
        a=ResearchGap("a",self.problem,"DEPENDENCY","a","a",.5,.9,.5,.5,.5,.5)
        b=ResearchGap("b",self.problem,"DEPENDENCY","b","b",.5,.1,.5,.5,.5,.5)
        ranks=prioritize_research_gaps((b,a))
        self.assertEqual(ranks[0].gap_id,"a")
    def test_effort_dampens_priority(self):
        a=ResearchGap("a",self.problem,"EVIDENCE","a","a",.7,.7,.7,.7,.7,.1)
        b=ResearchGap("b",self.problem,"EVIDENCE","b","b",.7,.7,.7,.7,.7,.9)
        self.assertGreater(prioritize_research_gaps((a,b))[0].priority_score,prioritize_research_gaps((a,b))[1].priority_score)
    def test_tie_break_is_stable(self):
        a=ResearchGap("a",self.problem,"EVIDENCE","a","a",.5,.5,.5,.5,.5,.5)
        b=ResearchGap("b",self.problem,"EVIDENCE","b","b",.5,.5,.5,.5,.5,.5)
        self.assertEqual([x.gap_id for x in prioritize_research_gaps((b,a))],["a","b"])
    def test_action_recommendation(self):
        self.assertIn("lemmas",prioritize_research_gaps((self.gap,))[0].recommended_action)
    def test_invalid_gap_score_rejected(self):
        bad=ResearchGap("x",self.problem,"EVIDENCE","x","x",1.2,.5,.5,.5,.5,.5)
        with self.assertRaises(ValueError): prioritize_research_gaps((bad,))
    def test_invalid_gap_type_rejected(self):
        bad=ResearchGap("x",self.problem,"MAGIC","x","x",.5,.5,.5,.5,.5,.5)
        with self.assertRaises(ValueError): prioritize_research_gaps((bad,))
    def test_noncanonical_problem_rejected(self):
        bad=ResearchGap("x","poincare","EVIDENCE","x","x",.5,.5,.5,.5,.5,.5)
        with self.assertRaises(ValueError): prioritize_research_gaps((bad,))
    def test_duplicate_gap_rejected(self):
        with self.assertRaises(ValueError): prioritize_research_gaps((self.gap,self.gap))
    def test_verified_evidence_ready_not_closed(self):
        row=evaluate_gap_feedback((self.gap,),(self.ev,))[0]
        self.assertEqual(row.resulting_state,"READY_FOR_REVIEW")
        self.assertFalse(row.closure_authorized)
    def test_external_authority_can_close(self):
        row=evaluate_gap_feedback((self.gap,),(self.ev,),external_closure_authorizations={"g1":sha("authority")},external_closure_authorization_verifier=lambda gap,digest: True)[0]
        self.assertEqual(row.resulting_state,"CLOSED_BY_EXTERNAL_AUTHORITY")
        self.assertTrue(row.closure_authorized)
    def test_authorization_without_verified_evidence_blocked(self):
        proposed=ResearchEvidence("e2","g1",self.problem,sha("draft"),"PROPOSED","draft")
        row=evaluate_gap_feedback((self.gap,),(proposed,),external_closure_authorizations={"g1":sha("authority")})[0]
        self.assertEqual(row.resulting_state,"BLOCKED")
    def test_closure_authorization_without_verifier_blocked(self):
        row=evaluate_gap_feedback((self.gap,),(self.ev,),external_closure_authorizations={"g1":sha("authority")})[0]
        self.assertEqual(row.resulting_state,"BLOCKED")
    def test_collected_evidence_pending(self):
        collected=ResearchEvidence("e2","g1",self.problem,sha("draft"),"COLLECTED","local run")
        self.assertEqual(evaluate_gap_feedback((self.gap,),(collected,))[0].resulting_state,"EVIDENCE_PENDING")
    def test_rejected_evidence_blocks(self):
        rejected=ResearchEvidence("e2","g1",self.problem,sha("bad"),"REJECTED","failed test")
        self.assertEqual(evaluate_gap_feedback((self.gap,),(rejected,))[0].resulting_state,"BLOCKED")
    def test_no_evidence_keeps_open(self):
        self.assertEqual(evaluate_gap_feedback((self.gap,),())[0].resulting_state,"OPEN")
    def test_duplicate_evidence_rejected(self):
        with self.assertRaises(ValueError): evaluate_gap_feedback((self.gap,),(self.ev,self.ev))
    def test_unknown_gap_evidence_rejected(self):
        other=ResearchEvidence("e2","unknown",self.problem,sha("x"),"COLLECTED","test")
        with self.assertRaises(ValueError): evaluate_gap_feedback((self.gap,),(other,))
    def test_cross_problem_evidence_rejected(self):
        other=ResearchEvidence("e2","g1",OPEN_PROBLEM_IDS[1],sha("x"),"COLLECTED","test")
        with self.assertRaises(ValueError): evaluate_gap_feedback((self.gap,),(other,))
    def test_verified_evidence_requires_reviewer(self):
        bad=ResearchEvidence("e2","g1",self.problem,sha("x"),"INDEPENDENTLY_VERIFIED","replay")
        with self.assertRaises(ValueError): evaluate_gap_feedback((self.gap,),(bad,))
    def test_bad_digest_rejected(self):
        bad=ResearchEvidence("e2","g1",self.problem,"bad","COLLECTED","test")
        with self.assertRaises(ValueError): evaluate_gap_feedback((self.gap,),(bad,))
    def test_report_preserves_proof_invariants(self):
        report=build_research_feedback_report(self.problem,(self.gap,),(self.ev,))
        self.assertEqual(report.proof_validity,"NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)
    def test_report_counts(self):
        report=build_research_feedback_report(self.problem,(self.gap,),(self.ev,))
        self.assertEqual(report.review_ready_gap_count,1)
        self.assertEqual(report.closed_gap_count,0)
    def test_portfolio_canonical_six(self):
        portfolio=build_six_problem_feedback_portfolio({self.problem:(self.gap,)},{self.problem:(self.ev,)})
        self.assertEqual(tuple(x[0] for x in portfolio["problem_reports"]),OPEN_PROBLEM_IDS)
    def test_portfolio_rejects_unknown_problem(self):
        with self.assertRaises(ValueError): build_six_problem_feedback_portfolio({"unknown":()}, {})
    def test_report_rejects_cross_problem_gap(self):
        other=ResearchGap("g2",OPEN_PROBLEM_IDS[1],"EVIDENCE","wrong problem","o",.2,.2,.2,.2,.2,.2)
        with self.assertRaises(ValueError): build_research_feedback_report(self.problem,(other,),())

if __name__=="__main__": unittest.main()
