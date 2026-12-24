import unittest

from imia.campaign_pipeline import attach_domain_evidence, campaign_pipeline_dashboard
from imia.six_campaign_cycle import IDS, probe


class CampaignPipelineTests(unittest.TestCase):
    def test_all_six_probes_are_registered_as_smoke_tests(self):
        environment = {"python": "test"}
        campaigns = []
        for problem_id in IDS:
            result = probe(problem_id)
            campaigns.append(attach_domain_evidence({
                "problem_id": problem_id,
                "probe": result,
                "same_runtime_replay": True,
                "independent_reproduction": "NOT_RUN",
                "formal_proof": "NOT_RUN",
            }, environment))
        dashboard = campaign_pipeline_dashboard(campaigns)
        self.assertEqual(dashboard["campaigns_total"], 6)
        self.assertEqual(dashboard["smoke_tests"], 6)
        self.assertEqual(dashboard["domain_faithful_bounded"], 0)
        self.assertEqual(dashboard["independent_reproductions"], 0)
        self.assertEqual(dashboard["independent_verification_pending"], 6)
        self.assertEqual(dashboard["assurance"], "BLOCKED")
        for item in campaigns:
            self.assertEqual(item["model_validation"]["classification"], "SMOKE_TEST_ONLY")
            self.assertEqual(item["independent_verification_record"]["status"], "NOT_RUN")
            self.assertEqual(len(item["evidence_envelope"]["output_sha256"]), 64)
            self.assertFalse(item["solution_claim"])

    def test_missing_probe_output_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "probe must retain scope and output"):
            attach_domain_evidence({"problem_id": "riemann-hypothesis", "probe": {}}, {})

    def test_unknown_problem_is_rejected(self):
        with self.assertRaises(KeyError):
            attach_domain_evidence({"problem_id": "not-a-track", "probe": {"scope": "x", "output": 1}}, {})

    def test_dashboard_does_not_count_same_runtime_replay_as_reproduction(self):
        item = {
            "same_runtime_replay": True,
            "independent_verification_record": {"status": "NOT_RUN"},
            "model_submission": {"experiment_class": "SMOKE_TEST_ONLY"},
        }
        result = campaign_pipeline_dashboard([item])
        self.assertEqual(result["independent_reproductions"], 0)
        self.assertEqual(result["independent_verification_pending"], 1)


if __name__ == "__main__":
    unittest.main()
