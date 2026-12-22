import unittest
from datetime import datetime, timezone
from imia.workflow import run_problem
from imia.integration_acceptance import example, digest
from imia.temporal_registry import TemporalRegistry
from imia.evidence_lifecycle import EvidenceLifecycle
from imia.recovery_worker import RecoveryWorker


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.reg = TemporalRegistry(":memory:")
        self.life = EvidenceLifecycle(self.reg, {"reviewer"})
        self.worker = RecoveryWorker(self.life)
        self.artifact = run_problem(example())
        self.now = datetime(2026, 1, 2, tzinfo=timezone.utc)

    def tearDown(self):
        self.reg.close()

    def manifest(self, version):
        pin = digest(self.artifact)
        records = [{"researcher": "b", "institution": "lab-b",
            "artifact_digest": pin, "version": version, "outcome": "REPRODUCED",
            "evidence_uri": "urn:test", "evidence_digest": "a" * 64}]
        return {"artifact_digest": pin, "version": version, "producer": "a",
            "issued_at": "2026-01-01T00:00:00Z",
            "expires_at": "2026-02-01T00:00:00Z",
            "reproductions": records, "evidence_sufficiency": "SUFFICIENT",
            "review": {"reviewer": "reviewer", "decision": "APPROVE",
                "rationale": "fixture", "artifact_digest": pin, "version": version,
                "evidence_digest": digest(records)}}

    def test_sweep_invalidates_and_blocks(self):
        self.reg.put("a", self.artifact, {})
        self.life.register("a", self.manifest(1))
        self.reg.review("a", True)
        self.reg.put("b", self.artifact, {"a": digest(self.artifact)})
        self.life.register("b", self.manifest(1))
        self.reg.review("b", True)
        self.worker.run(now=self.now)
        self.assertEqual(self.life.queue(), [])
        result = self.worker.run(now=datetime(2026, 2, 1, tzinfo=timezone.utc))
        self.assertTrue(self.reg.snapshot()["a"]["stale"])
        self.assertTrue(self.reg.snapshot()["b"]["stale"])
        self.assertEqual({x["node"] for x in self.life.queue()}, {"a", "b"})
        self.assertTrue(all(x["status"] == "BLOCKED" for x in result["attempts"]))

    def test_recovery_requires_review(self):
        self.reg.put("a", self.artifact, {})
        self.life.register("a", self.manifest(1))
        self.reg.review("a", True)
        self.life.evaluate("a", now=datetime(2026, 2, 1, tzinfo=timezone.utc))
        result = self.worker.recover("a", self.artifact, {}, self.manifest(2), now=self.now)
        self.assertEqual(result["version"], 2)
        self.assertEqual(self.worker.controller.evaluate("a", now=self.now)["status"], "BLOCKED")
        self.reg.review("a", True)
        self.assertEqual(self.worker.controller.evaluate("a", now=self.now, resolve=True)["status"],
                         "AUTHORIZED_METADATA_ACCEPTANCE")
        self.assertEqual(self.life.queue(), [])

    def test_recovery_does_not_restore_descendants(self):
        self.reg.put("a", self.artifact, {})
        self.life.register("a", self.manifest(1))
        self.reg.review("a", True)
        self.reg.put("b", self.artifact, {"a": digest(self.artifact)})
        self.life.register("b", self.manifest(1))
        self.reg.review("b", True)
        self.life.evaluate("a", now=datetime(2026, 2, 1, tzinfo=timezone.utc))
        self.worker.recover("a", self.artifact, {}, self.manifest(2), now=self.now)
        self.reg.review("a", True)
        self.assertTrue(self.reg.snapshot()["b"]["stale"])
        self.assertEqual(self.worker.controller.evaluate("b", now=self.now)["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
