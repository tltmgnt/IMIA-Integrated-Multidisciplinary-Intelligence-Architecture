import unittest

from imia.alr import build_experiment_spec
from imia.alr_closed_loop import CandidateExperiment, ClosedLoopResearchEngine
from imia.alr_evidence import (
    create_evidence_bundle,
    run_adversarial_evidence_checks,
    validate_evidence_bundle,
)


def make_spec():
    return build_experiment_spec(
        experiment_id="evidence-exp",
        title="Evidence bundle test",
        objective="Validate software evidence packaging.",
        sample_ids=["sample-1"],
        instruments=["sim-instrument"],
        protocol=[{"step": 1, "action": "simulate"}],
        measurements=[{"name": "response", "unit": "arb"}],
        constraints={"simulation": {
            "parameter_name": "dose",
            "parameters": {"dose": 2.0},
            "models": {"response": {"base": 1.0, "slope": 2.0, "noise": 0.0}},
        }},
    )


class ALREvidenceTests(unittest.TestCase):
    def setUp(self):
        self.spec = make_spec()
        self.result = ClosedLoopResearchEngine().run([
            CandidateExperiment(self.spec, expected_information_gain=1.0)
        ])
        self.bundle = create_evidence_bundle(
            self.spec, self.result,
            provenance={"producer": "IMIA-ALR simulation", "source_kind": "synthetic"},
        )

    def test_valid_simulation_evidence_bundle(self):
        verdict = validate_evidence_bundle(self.bundle)
        self.assertTrue(verdict["valid"], verdict["errors"])
        self.assertEqual(verdict["evidence_status"], "SOFTWARE_EVIDENCE_VALIDATED")
        self.assertEqual(verdict["measurement_count"], 1)

    def test_bundle_digest_detects_payload_tampering(self):
        changed = dict(self.bundle)
        changed["execution_result"] = dict(self.bundle["execution_result"])
        changed["execution_result"]["status"] = "INCONCLUSIVE_OR_SUSPENDED"
        verdict = validate_evidence_bundle(changed)
        self.assertFalse(verdict["valid"])
        self.assertIn("bundle content digest mismatch", verdict["errors"])

    def test_physical_mode_is_rejected_even_with_recomputed_digest(self):
        from imia.alr_evidence import _digest, _payload
        changed = dict(self.bundle)
        changed["execution_result"] = dict(self.bundle["execution_result"])
        changed["execution_result"]["execution_mode"] = "physical"
        changed["content_digest"] = _digest(_payload(changed))
        verdict = validate_evidence_bundle(changed)
        self.assertFalse(verdict["valid"])
        self.assertTrue(any("synthetic simulation" in e for e in verdict["errors"]))

    def test_adversarial_mutations_are_all_detected(self):
        report = run_adversarial_evidence_checks(self.bundle)
        self.assertTrue(report["all_attacks_rejected"], report["outcomes"])
        self.assertEqual(report["attack_count"], 6)

    def test_replay_digest_must_match_retained_result(self):
        from copy import deepcopy
        from imia.alr_evidence import _digest, _payload
        changed = deepcopy(self.bundle)
        changed["execution_result"]["iterations"][0]["replay"]["replay_digest"] = "0" * 64
        changed["content_digest"] = _digest(_payload(changed))
        verdict = validate_evidence_bundle(changed)
        self.assertFalse(verdict["valid"])
        self.assertTrue(any("replay digest does not match" in e for e in verdict["errors"]))

    def test_claim_promotion_is_rejected(self):
        from imia.alr_evidence import _digest, _payload
        changed = dict(self.bundle)
        changed["execution_result"] = dict(self.bundle["execution_result"])
        changed["execution_result"]["claim_gate"] = dict(self.bundle["execution_result"]["claim_gate"])
        changed["execution_result"]["claim_gate"]["scientific_claim_promoted"] = True
        changed["content_digest"] = _digest(_payload(changed))
        verdict = validate_evidence_bundle(changed)
        self.assertFalse(verdict["valid"])
        self.assertIn("scientific claim promotion is prohibited by this evidence gate", verdict["errors"])


if __name__ == "__main__":
    unittest.main()
