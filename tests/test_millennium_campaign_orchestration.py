"""Synthetic tests for six-problem Millennium research campaign orchestration."""
import unittest
from dataclasses import replace

from imia.millennium_campaign_orchestration import (
    build_portfolio_report, create_campaign_registry, register_campaign,
    update_campaign_track, validate_campaign_registry, validate_portfolio_report,
)

H, S, E = "a"*64, "b"*64, "c"*64
QUESTION = "Investigate a precisely scoped research direction."
TARGET = "The canonical open problem statement."


class MillenniumCampaignOrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.registry = create_campaign_registry("portfolio-1")

    def register(self, registry=None, problem="riemann-hypothesis", campaign="campaign-1"):
        return register_campaign(registry or self.registry, campaign_id=campaign,
            problem_id=problem, research_question=QUESTION, conjecture_or_target=TARGET,
            statement_id=problem+"-v1", statement_version=1,
            statement_sha256=H, source_sha256=S)

    def test_create_empty_portfolio(self):
        report = build_portfolio_report("portfolio", self.registry)
        self.assertEqual(report.open_problem_count, 6)
        self.assertEqual(len(report.uncovered_problem_ids), 6)

    def test_register_open_problem_campaign(self):
        r = self.register()
        validate_campaign_registry(r)
        self.assertEqual(r.campaigns[0].problem_id, "riemann-hypothesis")

    def test_all_six_open_problems_supported(self):
        r = self.registry
        ids = ("riemann-hypothesis", "p-vs-np", "navier-stokes",
               "yang-mills", "hodge-conjecture", "birch-swinnerton-dyer")
        for i, problem in enumerate(ids):
            r = self.register(r, problem, "campaign-"+str(i))
        self.assertEqual(len(r.campaigns), 6)
        self.assertFalse(build_portfolio_report("six", r).uncovered_problem_ids)

    def test_solved_poincare_rejected_for_active_campaign(self):
        with self.assertRaises(ValueError):
            self.register(problem="poincare-conjecture")

    def test_duplicate_campaign_rejected(self):
        r = self.register()
        with self.assertRaises(ValueError):
            self.register(r)

    def test_tracks_match_problem_adapter(self):
        r = self.register()
        self.assertGreater(len(r.campaigns[0].tracks), 1)

    def test_track_evidence_requires_digest(self):
        r = self.register()
        track = r.campaigns[0].tracks[0].track_id
        with self.assertRaises(ValueError):
            update_campaign_track(r, campaign_id="campaign-1",
                                  track_id=track, status="EVIDENCE_RECORDED")

    def test_record_track_evidence_updates_coverage(self):
        r = self.register()
        track = r.campaigns[0].tracks[0].track_id
        r = update_campaign_track(r, campaign_id="campaign-1",
            track_id=track, status="EVIDENCE_RECORDED", evidence_sha256=E,
            notes="Synthetic evidence reference.")
        report = build_portfolio_report("portfolio", r)
        self.assertGreater(report.campaign_assessments[0].evidence_coverage, 0)

    def test_blocked_track_blocks_campaign(self):
        r = self.register()
        track = r.campaigns[0].tracks[0].track_id
        r = update_campaign_track(r, campaign_id="campaign-1",
                                  track_id=track, status="BLOCKED")
        self.assertEqual(build_portfolio_report("p", r).campaign_assessments[0].campaign_state, "BLOCKED")

    def test_track_update_rejects_unknown_track(self):
        r = self.register()
        with self.assertRaises(ValueError):
            update_campaign_track(r, campaign_id="campaign-1",
                                  track_id="unknown", status="PLANNED")

    def test_portfolio_integrity(self):
        report = build_portfolio_report("p", self.register())
        validate_portfolio_report(report)
        with self.assertRaises(ValueError):
            validate_portfolio_report(replace(report, theorem_resolution="PROVEN"))

    def test_stale_campaign_digest_rejected(self):
        r = self.register()
        bad_campaign = replace(r.campaigns[0], research_question="tampered")
        bad = replace(r, campaigns=(bad_campaign,))
        with self.assertRaises(ValueError):
            validate_campaign_registry(bad)

    def test_problem_specific_tracks_are_distinct(self):
        a = self.register()
        b = self.register(a, "p-vs-np", "campaign-2")
        self.assertNotEqual(tuple(x.name for x in b.campaigns[0].tracks),
                            tuple(x.name for x in b.campaigns[1].tracks))


if __name__ == "__main__":
    unittest.main()
