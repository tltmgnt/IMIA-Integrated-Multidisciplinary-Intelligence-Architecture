import copy
import unittest

from imia.campaign_pipeline import (
    attach_domain_evidence,
    campaign_pipeline_dashboard,
    validate_campaign_evidence,
)
from imia.six_campaign_cycle import IDS, probe


class CampaignPipelineTests(unittest.TestCase):
    def make_campaign(self, problem_id="riemann-hypothesis"):
        return attach_domain_evidence({
            "problem_id": problem_id,
            "inputs": {"problem_id": problem_id, "parameters": {"n": 100}},
            "probe": probe(problem_id),
            "same_runtime_replay": True,
            "formal_proof": "NOT_RUN",
        }, {"python": "test", "dependencies": {"imia": "test"}})

    def test_all_six_probes_are_registered_as_smoke_tests(self):
        campaigns = [self.make_campaign(problem_id) for problem_id in IDS]
        dashboard = campaign_pipeline_dashboard(campaigns)
        self.assertEqual(dashboard["campaigns_total"], 6)
        self.assertEqual(dashboard["smoke_tests"], 6)
        self.assertEqual(dashboard["domain_faithful_bounded"], 0)
        self.assertEqual(dashboard["independent_reproductions"], 0)
        self.assertEqual(dashboard["independent_verification_pending"], 6)
        self.assertEqual(dashboard["evidence_integrity_passed"], 6)
        self.assertEqual(dashboard["evidence_integrity_failed"], 0)
        self.assertEqual(dashboard["assurance"], "BLOCKED")
        for item in campaigns:
            self.assertEqual(item["model_validation"]["classification"], "SMOKE_TEST_ONLY")
            self.assertEqual(item["independent_verification_record"]["status"], "NOT_RUN")
            self.assertFalse(item["solution_claim"])

    def test_missing_probe_output_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "probe must retain scope and output"):
            attach_domain_evidence({"problem_id": "riemann-hypothesis", "probe": {}}, {})

    def test_unknown_problem_is_rejected(self):
        with self.assertRaises(KeyError):
            attach_domain_evidence({"problem_id": "not-a-track", "probe": {"scope": "x", "output": 1}}, {})

    def test_output_tampering_is_detected(self):
        item = self.make_campaign()
        item["probe"]["output"] = [999]
        result = validate_campaign_evidence(item)
        self.assertFalse(result["valid"])
        self.assertIn("output_sha256 mismatch", result["errors"])

    def test_frozen_input_tampering_is_detected(self):
        item = self.make_campaign()
        item["evidence_envelope"]["frozen_input"]["parameters"]["n"] = 101
        result = validate_campaign_evidence(item)
        self.assertFalse(result["valid"])
        self.assertIn("frozen_input_sha256 mismatch", result["errors"])

    def test_environment_tampering_is_detected(self):
        item = self.make_campaign()
        item["evidence_envelope"]["environment"]["python"] = "tampered"
        result = validate_campaign_evidence(item)
        self.assertFalse(result["valid"])
        self.assertIn("environment_sha256 mismatch", result["errors"])

    def test_forged_verified_label_is_not_counted(self):
        item = self.make_campaign()
        item["independent_verification_record"]["status"] = "VERIFIED"
        dashboard = campaign_pipeline_dashboard([item])
        self.assertEqual(dashboard["independent_reproductions"], 0)
        self.assertEqual(dashboard["independent_verification_candidates"], 0)

    def test_same_runtime_replay_is_not_independent_reproduction(self):
        item = self.make_campaign()
        dashboard = campaign_pipeline_dashboard([item])
        self.assertEqual(dashboard["independent_reproductions"], 0)
        self.assertEqual(dashboard["independent_verification_pending"], 1)

    def test_bad_verifier_digest_is_not_counted(self):
        item = self.make_campaign()
        item["independent_verification_record"] = {
            "schema": "imia.independent-verification/1.0",
            "verification_mode": "INDEPENDENT_IMPLEMENTATION",
            "candidate_implementation_id": "impl-a",
            "verifier_implementation_id": "impl-b",
            "frozen_input_sha256": "0" * 64,
            "candidate_output_sha256": "1" * 64,
            "verifier_output_sha256": "1" * 64,
            "separate_authoring_attested": True,
            "comparison_method": "canonical digest equality",
            "outcome": "MATCH",
        }
        item["formal_proof"] = "VERIFIED"
        dashboard = campaign_pipeline_dashboard([item])
        self.assertEqual(dashboard["independent_verification_candidates"], 0)
        self.assertEqual(dashboard["independent_reproductions"], 0)
        self.assertEqual(dashboard["formal_proofs"], 0)


if __name__ == "__main__":
    unittest.main()
