import unittest
from datetime import datetime, timezone
from copy import deepcopy
from imia.workflow import run_problem
from imia.integration_acceptance import example, digest
from imia.evidence_registry import assess_evidence


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.artifact = run_problem(example())
        pin = digest(self.artifact)
        self.now = datetime(2026, 1, 2, tzinfo=timezone.utc)
        records = [{"researcher": "researcher-b", "institution": "lab-b",
                    "artifact_digest": pin, "version": 1, "outcome": "REPRODUCED",
                    "evidence_uri": "urn:example:report", "evidence_digest": "a" * 64}]
        self.manifest = {"artifact_digest": pin, "version": 1, "producer": "researcher-a",
                         "issued_at": "2026-01-01T00:00:00Z",
                         "expires_at": "2026-02-01T00:00:00Z",
                         "reproductions": records, "evidence_sufficiency": "SUFFICIENT",
                         "review": {"reviewer": "reviewer", "decision": "APPROVE",
                                    "rationale": "Reviewed declared evidence",
                                    "artifact_digest": pin, "version": 1,
                                    "evidence_digest": digest(records)}}

    def assess(self, manifest=None, now=None):
        return assess_evidence(self.manifest if manifest is None else manifest,
                               self.artifact, 1, now=now or self.now,
                               authorized_reviewers={"reviewer"})

    def test_metadata_only(self):
        result = self.assess()
        self.assertEqual(result["status"], "METADATA_REQUIREMENTS_MET")
        self.assertFalse(result["scientific_validation"])

    def test_expiration(self):
        self.assertEqual(self.assess(now=datetime(2026, 2, 1, tzinfo=timezone.utc))["status"], "BLOCKED")

    def test_changed_record(self):
        self.manifest["reproductions"][0]["evidence_digest"] = "b" * 64
        self.assertEqual(self.assess()["status"], "BLOCKED")

    def test_self_reproduction(self):
        self.manifest["reproductions"][0]["researcher"] = "researcher-a"
        self.assertEqual(self.assess()["status"], "BLOCKED")

    def test_unauthorized_and_version(self):
        self.manifest["review"]["reviewer"] = "other"
        self.manifest["version"] = 2
        self.assertEqual(self.assess()["status"], "BLOCKED")

    def test_missing_evidence(self):
        self.manifest["reproductions"] = []
        self.assertEqual(self.assess()["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
