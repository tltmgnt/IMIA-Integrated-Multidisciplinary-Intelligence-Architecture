import hashlib
import unittest
from datetime import datetime, timezone

from imia.reproduction_engine import ReproductionEngine
from imia.hypothesis_evidence import EvidenceWeightedRevalidation
from imia.experimental_evidence_integration import (
    ExperimentalEvidenceIntegration, ExperimentIntegrationError,
)


def sha(value):
    return "sha256:" + hashlib.sha256(value).hexdigest()


class ExperimentalEvidenceIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.reproduction = ReproductionEngine()
        self.evidence = EvidenceWeightedRevalidation()
        self.integration = ExperimentalEvidenceIntegration(self.reproduction, self.evidence)
        self.output = {"measurement": 42}
        self.expected = sha(b'{"measurement":42}')
        self.design = {
            "schema": "imia.discriminating-experiment-design/1.0",
            "report_id": "design-1", "claim_ids": ["claim-1"],
            "hypothesis_ids": ["H1", "H2"],
            "ranked_experiments": [{"experiment_id": "exp-1"}],
        }
        self.manifest = {"experiment_id": "exp-1", "claim_id": "claim-1",
            "code_digest": sha(b"code"), "dataset_digest": sha(b"data"),
            "environment_digest": sha(b"env"), "expected_output_digest": self.expected}
        self.approval = {"status": "ACCEPTED", "experiment_id": "exp-1",
            "reviewer": "reviewer-1", "receipt_id": "receipt-1"}
        self.profiles = {
            "H1": {"quality": .9, "independence": .8, "source_ref": "run://exp-1"},
            "H2": {"quality": .9, "independence": .8, "source_ref": "run://exp-1"},
        }
        self.interpretations = {
            "REPRODUCED": {"H1": "SUPPORTS", "H2": "CONTRADICTS"},
            "FAILED": {"H1": "CONTRADICTS", "H2": "SUPPORTS"},
            "INCONCLUSIVE": {"H1": "INCONCLUSIVE", "H2": "INCONCLUSIVE"},
        }

    def tearDown(self):
        self.integration.close(); self.evidence.close(); self.reproduction.close()

    def execute(self, **overrides):
        args = dict(design_report=self.design, experiment_id="exp-1",
            approval=self.approval, manifest=self.manifest,
            runner=lambda manifest: self.output, executor_id="worker-1",
            evidence_profiles=self.profiles,
            interpretation_by_status=self.interpretations,
            now=datetime(2026,1,1,tzinfo=timezone.utc))
        args.update(overrides)
        return self.integration.execute_approved(**args)

    def test_approved_execution_registers_linked_evidence(self):
        result = self.execute()
        self.assertEqual(result["reproduction"]["status"], "REPRODUCED")
        self.assertEqual(len(result["evidence_records"]), 2)
        self.assertTrue(all(x["source_digest"] == result["reproduction"]["record_hash"]
                            for x in result["evidence_records"]))
        self.assertFalse(result["claim_state_changed"])

    def test_missing_approval_blocks_runner(self):
        called = []
        with self.assertRaises(ExperimentIntegrationError):
            self.execute(approval={"status":"PENDING"}, runner=lambda m: called.append(m))
        self.assertEqual(called, [])

    def test_wrong_experiment_approval_rejected(self):
        with self.assertRaises(ExperimentIntegrationError):
            self.execute(approval={**self.approval, "experiment_id":"other"})

    def test_manifest_claim_must_match_design(self):
        with self.assertRaises(ExperimentIntegrationError):
            self.execute(manifest={**self.manifest, "claim_id":"other"})

    def test_candidate_must_be_in_design(self):
        with self.assertRaises(ExperimentIntegrationError):
            self.execute(experiment_id="missing")

    def test_inconclusive_execution_registers_inconclusive_evidence(self):
        result = self.execute(manifest={k:v for k,v in self.manifest.items()
            if k != "expected_output_digest"})
        self.assertEqual(result["reproduction"]["status"], "INCONCLUSIVE")
        self.assertTrue(all(x["outcome"] == "INCONCLUSIVE" for x in result["evidence_records"]))

    def test_assessments_do_not_change_claim_state(self):
        result = self.execute()
        self.assertTrue(all(x["state"] in {
            "SUPPORT_WEIGHT_PREDOMINANT", "CONTRADICTION_WEIGHT_PREDOMINANT",
            "MIXED_OR_UNRESOLVED_EVIDENCE"} for x in result["assessments"]))
        self.assertFalse(result["governance_transition_submitted"])

    def test_ledger_verifies(self):
        self.execute()
        self.assertTrue(self.integration.verify_ledger()["valid"])


if __name__ == "__main__":
    unittest.main()
