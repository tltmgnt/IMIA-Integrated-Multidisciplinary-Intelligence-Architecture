import unittest
from dataclasses import replace

from imia.research_outcome_assessment import (
    OUTCOME_TYPES, assess_research_outcomes, create_research_outcome_evidence,
    validate_research_outcome_report,
)


D = "a" * 64


class ResearchOutcomeAssessmentTests(unittest.TestCase):
    def item(self, outcome_id="out-1", kind="CONJECTURE_CANDIDATE", **extra):
        return create_research_outcome_evidence(
            outcome_id=outcome_id, problem_id="riemann-hypothesis",
            statement_id="rh-main", statement_version=1,
            statement_sha256=D, source_sha256="b" * 64,
            candidate_id="candidate-1", outcome_type=kind,
            description="Synthetic research artifact", **extra,
        )

    def test_all_outcome_types_are_defined(self):
        self.assertEqual(len(OUTCOME_TYPES), 6)

    def test_candidate_is_classified_without_proof_claim(self):
        report = assess_research_outcomes("assessment-1", [self.item()])
        self.assertEqual(report.assessments[0].outcome_type, "CONJECTURE_CANDIDATE")
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        validate_research_outcome_report(report)

    def test_computational_discovery_requires_result_digest(self):
        with self.assertRaisesRegex(ValueError, "result digest"):
            self.item(kind="COMPUTATIONAL_DISCOVERY")
        item = self.item(kind="COMPUTATIONAL_DISCOVERY", computational_result_sha256=D)
        self.assertEqual(item.outcome_type, "COMPUTATIONAL_DISCOVERY")

    def test_formal_result_requires_all_formal_evidence_references(self):
        with self.assertRaisesRegex(ValueError, "formal result requires"):
            self.item(kind="FORMAL_RESULT")
        item = self.item(
            kind="FORMAL_RESULT", formal_certificate_sha256=D,
            authenticated_attestation_sha256=D, independent_replay_sha256=D,
            proof_integrity_report_sha256=D,
        )
        self.assertEqual(item.outcome_type, "FORMAL_RESULT")

    def test_independent_contribution_requires_review_and_reproduction(self):
        with self.assertRaisesRegex(ValueError, "review and reproduction"):
            self.item(
                kind="INDEPENDENTLY_VALIDATED_CONTRIBUTION",
                formal_certificate_sha256=D, authenticated_attestation_sha256=D,
                independent_replay_sha256=D, proof_integrity_report_sha256=D,
            )
        item = self.item(
            kind="INDEPENDENTLY_VALIDATED_CONTRIBUTION",
            formal_certificate_sha256=D, authenticated_attestation_sha256=D,
            independent_replay_sha256=D, proof_integrity_report_sha256=D,
            independent_review_report_sha256=D, reproduction_report_sha256=D,
        )
        self.assertEqual(item.outcome_type, "INDEPENDENTLY_VALIDATED_CONTRIBUTION")

    def test_novelty_requires_corpus_and_search_coverage(self):
        with self.assertRaisesRegex(ValueError, "novelty_corpus_sha256"):
            self.item(novelty_class="POTENTIALLY_NOVEL")
        item = self.item(
            novelty_class="POTENTIALLY_NOVEL", novelty_corpus_sha256=D,
            novelty_search_coverage="arXiv + MathSciNet snapshot 2026-12",
        )
        self.assertEqual(item.novelty_class, "POTENTIALLY_NOVEL")

    def test_unknown_type_and_duplicate_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unsupported outcome_type"):
            self.item(kind="SOLVED")
        item = self.item()
        with self.assertRaisesRegex(ValueError, "duplicate outcome_id"):
            assess_research_outcomes("assessment-2", [item, item])

    def test_digest_tampering_is_detected(self):
        report = assess_research_outcomes("assessment-3", [self.item()])
        changed = replace(report.assessments[0], candidate_id="forged")
        tampered = replace(report, assessments=(changed,))
        with self.assertRaisesRegex(ValueError, "assessment digest mismatch"):
            validate_research_outcome_report(tampered)

    def test_report_aggregates_each_outcome_type(self):
        rows = [self.item("a"), self.item("b", "LEMMA_CANDIDATE"),
                self.item("c", "COUNTEREXAMPLE")]
        report = assess_research_outcomes("assessment-4", rows)
        counts = dict(report.counts_by_type)
        self.assertEqual(counts["CONJECTURE_CANDIDATE"], 1)
        self.assertEqual(counts["LEMMA_CANDIDATE"], 1)
        self.assertEqual(counts["COUNTEREXAMPLE"], 1)
        validate_research_outcome_report(report)

    def test_report_never_claims_theorem_resolution(self):
        report = assess_research_outcomes("assessment-5", [self.item()])
        self.assertEqual(report.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)


if __name__ == "__main__":
    unittest.main()
