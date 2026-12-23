"""Integration checks; run with the separate ResearchOS package installed."""
import importlib.util
import unittest

from imia.researchos_assurance import assess_campaign
from imia.six_campaign_cycle import run_cycle


@unittest.skipUnless(importlib.util.find_spec("researchos"), "ResearchOS not installed")
class ResearchOSAssuranceTests(unittest.TestCase):
    def test_scoped_assessments(self):
        for campaign in run_cycle()["campaigns"]:
            result = assess_campaign(campaign)
            self.assertEqual(result["status"], "SUPPORTED")
            self.assertEqual(result["assurance"], "BLOCKED")
            self.assertFalse(result["solution_claim"])
            self.assertEqual(result["independent_reproduction"], "NOT_RUN")

    def test_reject_changed_probe(self):
        campaign = run_cycle()["campaigns"][0]
        campaign["probe"]["scope"] = "changed"
        with self.assertRaises(ValueError):
            assess_campaign(campaign)
