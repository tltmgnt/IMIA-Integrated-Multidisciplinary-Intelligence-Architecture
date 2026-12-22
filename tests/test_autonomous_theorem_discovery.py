import unittest
from imia.autonomous_theorem_discovery import (
    DiscoveryBinding, create_candidate_proposal, create_novelty_assessment,
    EvidenceObservation, CounterexampleAssessment, evaluate_candidate,
    validate_evaluation,
)

def bound():
    return DiscoveryBinding("riemann-hypothesis","cand-1","obligation-1","stmt-v1",1,"a"*64,"b"*64)

def proposal(b=None):
    b=b or bound()
    return create_candidate_proposal(binding=b,candidate_kind="LEMMA",
        formal_or_informal_statement="A proposed auxiliary statement.",
        derivation_rationale="Derived from the registered proof obligation.",
        parent_obligation_ids=("obligation-1",),generator_id="generator-test")

def novelty(matches=()):
    return create_novelty_assessment(candidate_id="cand-1",corpus_id="corpus-v1",
        corpus_sha256="c"*64,search_method="declared exact and semantic search",
        searched_record_count=100,matches=matches,coverage_limitations="Finite declared corpus only.")

def obs(outcome="SUPPORTS",repro="REPRODUCED"):
    return EvidenceObservation("evidence-1","cand-1",outcome,"d"*64,repro,0.8,0.6)

def probe(state="NO_COUNTEREXAMPLE_FOUND"):
    return CounterexampleAssessment("cand-1",state,"bounded symbolic and numeric probes","e"*64,())

class AutonomousTheoremDiscoveryTests(unittest.TestCase):
    def test_candidate_proposal_is_bound_and_digest_checked(self):
        p=proposal()
        p.validate()
        self.assertEqual(p.binding.problem_id,"riemann-hypothesis")

    def test_candidate_statement_required(self):
        with self.assertRaises(ValueError):
            create_candidate_proposal(binding=bound(),candidate_kind="LEMMA",
                formal_or_informal_statement="",derivation_rationale="reason",
                parent_obligation_ids=("obligation-1",),generator_id="g")

    def test_candidate_digest_tampering_detected(self):
        p=proposal()
        from dataclasses import replace
        with self.assertRaises(ValueError): replace(p,formal_or_informal_statement="tampered").validate()

    def test_candidate_requires_parent_obligation(self):
        with self.assertRaises(ValueError):
            create_candidate_proposal(binding=bound(),candidate_kind="LEMMA",
                formal_or_informal_statement="statement",derivation_rationale="reason",
                parent_obligation_ids=(),generator_id="g")

    def test_stale_expected_binding_rejected(self):
        b=bound()
        stale=DiscoveryBinding(b.problem_id,b.candidate_id,b.obligation_id,b.statement_id,2,"f"*64,b.source_sha256)
        with self.assertRaises(ValueError):
            evaluate_candidate(proposal(b),novelty(),(obs(),),probe(),expected_binding=stale)

    def test_novelty_is_corpus_scoped(self):
        r=evaluate_candidate(proposal(),novelty(),(obs(),),probe(),expected_binding=bound())
        self.assertEqual(r.novelty_status,"POTENTIALLY_NOVEL_IN_DECLARED_CORPUS")
        self.assertEqual(r.corpus_id,"corpus-v1")

    def test_matching_corpus_record_blocks_novelty(self):
        r=evaluate_candidate(proposal(),novelty(("record-9",)),(obs(),),probe(),expected_binding=bound())
        self.assertEqual(r.novelty_status,"MATCHES_FOUND_OR_UNASSESSED")
        self.assertIn("POTENTIAL_DUPLICATE_WITHIN_DECLARED_CORPUS",r.blockers)

    def test_unsearched_corpus_blocks(self):
        n=create_novelty_assessment(candidate_id="cand-1",corpus_id="empty",
            corpus_sha256="c"*64,search_method="none",searched_record_count=0,
            matches=(),coverage_limitations="No records indexed.")
        r=evaluate_candidate(proposal(),n,(obs(),),probe(),expected_binding=bound())
        self.assertIn("NO_CORPUS_RECORDS_SEARCHED",r.blockers)

    def test_contradictory_evidence_blocks_formalization(self):
        r=evaluate_candidate(proposal(),novelty(),(obs("CONTRADICTS","NOT_REPRODUCED"),),probe(),expected_binding=bound())
        self.assertIn("CONTRADICTORY_EVIDENCE_REQUIRES_REVIEW",r.blockers)
        self.assertNotEqual(r.recommendation,"ELIGIBLE_FOR_FORMALIZATION_REVIEW")

    def test_unreproduced_support_not_sufficient(self):
        r=evaluate_candidate(proposal(),novelty(),(obs("SUPPORTS","NOT_REPRODUCED"),),probe(),expected_binding=bound())
        self.assertNotEqual(r.recommendation,"ELIGIBLE_FOR_FORMALIZATION_REVIEW")

    def test_counterexample_found_requires_resolution(self):
        r=evaluate_candidate(proposal(),novelty(),(obs(),),probe("COUNTEREXAMPLE_FOUND"),expected_binding=bound())
        self.assertIn("COUNTEREXAMPLE_REQUIRES_RESOLUTION",r.blockers)

    def test_inconclusive_probe_blocks(self):
        r=evaluate_candidate(proposal(),novelty(),(obs(),),probe("INCONCLUSIVE"),expected_binding=bound())
        self.assertIn("COUNTEREXAMPLE_ANALYSIS_INCOMPLETE",r.blockers)

    def test_duplicate_evidence_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_candidate(proposal(),novelty(),(obs(),obs()),probe(),expected_binding=bound())

    def test_reproducible_support_can_be_recommended_for_formalization_review(self):
        r=evaluate_candidate(proposal(),novelty(),(obs(),),probe(),expected_binding=bound())
        self.assertEqual(r.recommendation,"ELIGIBLE_FOR_FORMALIZATION_REVIEW")
        self.assertEqual(r.proof_validity,"NOT_VERIFIED")
        self.assertEqual(r.theorem_resolution,"NOT_ASSESSED")

    def test_report_cannot_promote_proof_state(self):
        r=evaluate_candidate(proposal(),novelty(),(obs(),),probe(),expected_binding=bound())
        validate_evaluation(r)
        from dataclasses import replace
        with self.assertRaises(ValueError): validate_evaluation(replace(r,proof_validity="PROVED"))

if __name__ == "__main__":
    unittest.main()
