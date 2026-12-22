import unittest
from dataclasses import replace

from imia.science_portfolio_campaign_215 import (
    CAMPAIGN_STAGES, SCIENCE_DOMAINS, campaign_dashboard,
    create_all_sciences_campaign, create_domain_campaign, portfolio_manifest,
)


class AllSciencesCampaignTests(unittest.TestCase):
    def setUp(self):
        self.portfolio = create_all_sciences_campaign()

    def test_campaign_covers_every_registered_domain(self):
        self.assertEqual(self.portfolio.domain_ids, tuple(SCIENCE_DOMAINS))
        self.assertEqual(self.portfolio.campaign_count, len(SCIENCE_DOMAINS))

    def test_every_discipline_has_a_track(self):
        expected = sum(len(v) for v in SCIENCE_DOMAINS.values())
        self.assertEqual(self.portfolio.discipline_count, expected)
        self.assertEqual(sum(len(c.tracks) for c in self.portfolio.campaigns), expected)

    def test_each_campaign_has_complete_stage_plan(self):
        for campaign in self.portfolio.campaigns:
            self.assertEqual(campaign.stages, CAMPAIGN_STAGES)
            self.assertEqual(len(campaign.stage_states), len(CAMPAIGN_STAGES))
            self.assertTrue(all(s == "PLANNED" for _, s in campaign.stage_states))

    def test_campaign_creation_does_not_claim_execution(self):
        dashboard = campaign_dashboard(self.portfolio)
        self.assertFalse(dashboard["execution_claimed"])
        self.assertEqual(dashboard["evidence_count"], 0)
        self.assertEqual(dashboard["findings_count"], 0)

    def test_portfolio_digest_validates(self):
        self.assertEqual(self.portfolio.validate(), self.portfolio)

    def test_portfolio_tampering_detected(self):
        with self.assertRaises(ValueError):
            replace(self.portfolio, title="Changed").validate()

    def test_campaign_tampering_detected(self):
        campaign = self.portfolio.campaigns[0]
        with self.assertRaises(ValueError):
            replace(campaign, title="Changed").validate()

    def test_unknown_domain_rejected(self):
        with self.assertRaises(ValueError):
            create_domain_campaign("alchemy")

    def test_bad_portfolio_slug_rejected(self):
        with self.assertRaises(ValueError):
            create_all_sciences_campaign("../all")

    def test_domain_campaign_is_complete(self):
        campaign = create_domain_campaign("life_sciences")
        self.assertEqual(len(campaign.tracks), len(SCIENCE_DOMAINS["life_sciences"]))
        self.assertEqual(campaign.status, "PLANNED")

    def test_portfolio_manifest_is_serializable(self):
        import json
        encoded = json.dumps(portfolio_manifest(self.portfolio))
        self.assertIn("formal_sciences", encoded)
        self.assertIn("environmental_and_climate_sciences", encoded)

    def test_no_proof_promotion(self):
        for campaign in self.portfolio.campaigns:
            self.assertEqual(campaign.proof_validity, "NOT_VERIFIED")
            self.assertEqual(campaign.theorem_resolution, "NOT_ASSESSED")
            self.assertFalse(campaign.claim_state_mutated)

    def test_dashboard_stage_instances(self):
        dashboard = campaign_dashboard(self.portfolio)
        self.assertEqual(dashboard["planned_stage_instances"],
                         len(SCIENCE_DOMAINS) * len(CAMPAIGN_STAGES))

    def test_research_tracks_are_falsifiable_and_evidence_oriented(self):
        for campaign in self.portfolio.campaigns:
            for track in campaign.tracks:
                self.assertEqual(len(track.research_questions), 3)
                self.assertIn("falsifiable", track.research_questions[2])

    def test_catalog_is_not_empty(self):
        self.assertGreaterEqual(sum(len(v) for v in SCIENCE_DOMAINS.values()), 80)


if __name__ == "__main__":
    unittest.main()
