import unittest

from imia.discovery_quality_gate import DiscoveryPolicy, evaluate_discovery


def valid_dossier():
    return {
        "claim_id": "claim-001",
        "hypothesis": "Intervention A improves outcome B under condition C.",
        "artifact_version": "1.0.0",
        "provenance_complete": True,
        "reproducibility_package": True,
        "preregistered_method": True,
        "uncertainty_quantified": True,
        "counterevidence_reviewed": True,
        "evidence": [{"tier": "primary", "traceable": True}],
        "replications": [
            {"independent": True, "outcome": "reproduced"},
            {"independent": True, "outcome": "reproduced"},
        ],
        "adversarial_tests": [{"outcome": "passed"}],
        "authority_record": {"review_id": "review-verified-001"},
    }


class DiscoveryQualityGateTests(unittest.TestCase):
    def test_supported_only_when_all_gates_pass_and_authority_verifies(self):
        result = evaluate_discovery(
            valid_dossier(), authority_verifier=lambda record: record.get("review_id") == "review-verified-001"
        )
        self.assertEqual(result.status, "SUPPORTED")
        self.assertEqual(result.score, 100.0)
        self.assertEqual(result.failed_gates, ())

    def test_missing_independent_replication_blocks_support(self):
        dossier = valid_dossier()
        dossier["replications"] = [{"independent": True, "outcome": "reproduced"}]
        result = evaluate_discovery(
            dossier, authority_verifier=lambda _: True
        )
        self.assertEqual(result.status, "INCONCLUSIVE")
        self.assertIn("independent_replication_threshold", result.failed_gates)

    def test_failed_adversarial_test_blocks_support(self):
        dossier = valid_dossier()
        dossier["adversarial_tests"] = [{"outcome": "failed"}]
        result = evaluate_discovery(
            dossier, authority_verifier=lambda _: True
        )
        self.assertEqual(result.status, "INCONCLUSIVE")
        self.assertIn("adversarial_resistance", result.failed_gates)

    def test_unverified_authority_fails_closed(self):
        result = evaluate_discovery(valid_dossier())
        self.assertEqual(result.status, "INCONCLUSIVE")
        self.assertIn("verified_governance_authority", result.failed_gates)

    def test_explicit_falsification_rejects_claim(self):
        dossier = valid_dossier()
        dossier["falsification_confirmed"] = True
        result = evaluate_discovery(
            dossier, authority_verifier=lambda _: True
        )
        self.assertEqual(result.status, "REJECTED")

    def test_policy_can_relax_replication_threshold_but_not_truth_claim(self):
        dossier = valid_dossier()
        dossier["replications"] = [{"independent": True, "outcome": "reproduced"}]
        result = evaluate_discovery(
            dossier,
            policy=DiscoveryPolicy(min_independent_replications=1),
            authority_verifier=lambda _: True,
        )
        self.assertEqual(result.status, "SUPPORTED")
        self.assertIn("dossier quality, not objective truth", result.limitations[0])


if __name__ == "__main__":
    unittest.main()
