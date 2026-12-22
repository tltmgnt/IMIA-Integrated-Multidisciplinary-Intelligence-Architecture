import unittest
from datetime import datetime, timezone
from imia.workflow import run_problem
from imia.integration_acceptance import example, digest
from imia.temporal_registry import TemporalRegistry
from imia.evidence_lifecycle import EvidenceLifecycle


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.reg = TemporalRegistry(":memory:")
        self.life = EvidenceLifecycle(self.reg, {"reviewer"})
        self.artifact = run_problem(example())
        self.reg.put("a", self.artifact, {})
        pin = digest(self.artifact)
        records = [{"researcher": "b", "institution": "lab-b", "artifact_digest": pin,
                    "version": 1, "outcome": "REPRODUCED", "evidence_uri": "urn:test",
                    "evidence_digest": "a" * 64}]
        self.manifest = {"artifact_digest": pin, "version": 1, "producer": "a",
                         "issued_at": "2026-01-01T00:00:00Z",
                         "expires_at": "2026-02-01T00:00:00Z",
                         "reproductions": records, "evidence_sufficiency": "SUFFICIENT",
                         "review": {"reviewer": "reviewer", "decision": "APPROVE",
                                    "rationale": "fixture", "artifact_digest": pin,
                                    "version": 1, "evidence_digest": digest(records)}}
        self.now = datetime(2026, 1, 2, tzinfo=timezone.utc)

    def tearDown(self):
        self.reg.close()

    def test_expiry_invalidates_descendants(self):
        self.life.register("a", self.manifest)
        self.assertEqual(self.life.evaluate("a", now=self.now)["assessment"]["status"],
                         "METADATA_REQUIREMENTS_MET")
        self.reg.review("a", True)
        self.reg.put("b", self.artifact, {"a": digest(self.artifact)})
        self.reg.review("b", True)
        self.life.evaluate("a", now=datetime(2026, 2, 1, tzinfo=timezone.utc))
        self.assertTrue(self.reg.snapshot()["a"]["stale"])
        self.assertTrue(self.reg.snapshot()["b"]["stale"])
        self.assertEqual({x["node"] for x in self.life.queue()}, {"a", "b"})
        self.assertEqual(len(self.life.history("a")), 2)

    def test_revision_change_invalidates(self):
        self.life.register("a", self.manifest)
        self.reg.review("a", True)
        self.assertEqual(self.life.register("a", self.manifest), 2)
        self.assertTrue(self.reg.snapshot()["a"]["stale"])
        self.assertEqual(self.reg.evaluate("a")["status"], "BLOCKED")

    def test_missing_evidence_blocks(self):
        result = self.life.evaluate("a", now=self.now)
        self.assertEqual(result["assessment"]["status"], "BLOCKED")
        self.assertTrue(self.reg.snapshot()["a"]["stale"])
        self.assertFalse(result["scientific_validation"])


if __name__ == "__main__":
    unittest.main()
