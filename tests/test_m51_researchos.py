"""ResearchOS integration checks; mandatory in the dedicated M51 workflow."""
import importlib.util
import os
import unittest
from imia.six_campaign_cycle import run_cycle
from imia.researchos_assurance import assess_campaign
if importlib.util.find_spec("researchos") is None:
    if os.environ.get("IMIA_REQUIRE_RESEARCHOS") == "1":
        raise ImportError("ResearchOS is required for M51 assurance")
    raise unittest.SkipTest("ResearchOS optional in the default test suite")

from researchos import Claim, Evidence, EpistemicController, Status


class ResearchOSMandatoryTests(unittest.TestCase):
    def test_six_scoped_assessments(self):
        campaigns = run_cycle()["campaigns"]
        self.assertEqual(len(campaigns), 6)
        for campaign in campaigns:
            with self.subTest(problem=campaign["problem_id"]):
                result = assess_campaign(campaign)
                self.assertEqual(result["status"], "SUPPORTED")
                self.assertEqual(result["assurance"], "BLOCKED")
                self.assertFalse(result["solution_claim"])
                self.assertEqual(result["formal_proof"], "NOT_RUN")
                self.assertEqual(result["independent_reproduction"], "NOT_RUN")
                self.assertTrue(result["audit"])

    def test_changed_probe_rejected(self):
        campaign = run_cycle()["campaigns"][0]
        campaign["probe"]["scope"] += " changed"
        with self.assertRaises(ValueError):
            assess_campaign(campaign)

    def test_local_evidence_cannot_validate(self):
        controller = EpistemicController()
        controller.register(Claim(identifier="test", statement="Local observation"))
        controller.transition("test", Status.UNVERIFIED)
        controller.add_evidence("test", Evidence(identifier="local", source="local",
                                               supports=True, independently_verified=False))
        controller.transition("test", Status.SUPPORTED)
        with self.assertRaises(ValueError):
            controller.transition("test", Status.VALIDATED)
        self.assertEqual(controller.claims["test"].status, Status.SUPPORTED)


if __name__ == "__main__":
    unittest.main()
