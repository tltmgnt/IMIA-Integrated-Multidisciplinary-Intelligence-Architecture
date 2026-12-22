"""Synthetic tests for the six-campaign discovery benchmark."""
import hashlib
import json
import unittest
from dataclasses import replace
from imia.six_problem_evidence_dashboard_215 import MILLENNIUM_PROBLEMS
from imia.discovery_quality_assurance_222 import DiscoveryQualityPortfolio
from imia.six_campaign_discovery_benchmark_223 import build_six_campaign_benchmark, validate_six_campaign_benchmark

class SixCampaignBenchmark223Tests(unittest.TestCase):
    def empty_dossier(self):
        fields=dict(source_portfolio_sha256="a"*64,reviews=(),directions=(),pending_hypothesis_ids=(),
            accepted_for_test_ids=(),rejected_or_deferred_ids=(),score_semantics="heuristic only",
            proof_validity="NOT_VERIFIED",theorem_resolution="NOT_ASSESSED",claim_state_mutated=False)
        digest=hashlib.sha256(json.dumps(fields,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
        return DiscoveryQualityPortfolio(**fields,portfolio_sha256=digest)

    def test_all_six_campaigns_are_reported(self):
        report=build_six_campaign_benchmark(())
        self.assertEqual(report.campaign_count,6)
        self.assertEqual(len(report.campaign_metrics),6)
        self.assertFalse(report.complete_campaign_coverage)

    def test_missing_dossier_is_explicit(self):
        report=build_six_campaign_benchmark(())
        self.assertTrue(all(m.status=="NO_DOSSIER" for m in report.campaign_metrics))

    def test_duplicate_campaign_dossier_rejected(self):
        p=self.empty_dossier()
        with self.assertRaises(ValueError):
            build_six_campaign_benchmark(((MILLENNIUM_PROBLEMS[0],p),(MILLENNIUM_PROBLEMS[0],p)))

    def test_out_of_scope_campaign_rejected(self):
        with self.assertRaises(ValueError):
            build_six_campaign_benchmark((("unknown_problem",self.empty_dossier()),))

    def test_invalid_campaign_set_rejected(self):
        with self.assertRaises(ValueError):
            build_six_campaign_benchmark((),expected_problem_ids=("bad",))

    def test_duplicate_expected_campaign_rejected(self):
        with self.assertRaises(ValueError):
            build_six_campaign_benchmark((),expected_problem_ids=(MILLENNIUM_PROBLEMS[0],MILLENNIUM_PROBLEMS[0]))

    def test_dossier_is_counted_without_claiming_hypotheses(self):
        report=build_six_campaign_benchmark(((MILLENNIUM_PROBLEMS[0],self.empty_dossier()),))
        self.assertEqual(report.dossier_count,1)
        self.assertEqual(report.campaign_metrics[0].status,"AWAITING_REVIEW")
        self.assertEqual(report.campaign_metrics[0].hypothesis_count,0)

    def test_zero_denominator_is_defined(self):
        report=build_six_campaign_benchmark(())
        self.assertEqual(report.overall_review_coverage_percent,0.0)
        self.assertEqual(report.overall_novelty_resolution_percent,0.0)

    def test_proof_state_is_unchanged(self):
        report=build_six_campaign_benchmark(())
        self.assertEqual(report.proof_validity,"NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)

    def test_digest_tampering_detected(self):
        report=build_six_campaign_benchmark(())
        with self.assertRaises(ValueError):
            validate_six_campaign_benchmark(replace(report,total_hypotheses=1))

    def test_report_validates(self):
        self.assertTrue(validate_six_campaign_benchmark(build_six_campaign_benchmark(())))

if __name__=="__main__":
    unittest.main()
