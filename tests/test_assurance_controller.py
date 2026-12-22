import unittest
from datetime import datetime, timezone
from imia.workflow import run_problem
from imia.integration_acceptance import example, digest
from imia.temporal_registry import TemporalRegistry
from imia.evidence_lifecycle import EvidenceLifecycle
from imia.assurance_controller import AssuranceController


class AssuranceTests(unittest.TestCase):
    def setUp(self):
        self.reg = TemporalRegistry(":memory:")
        self.life = EvidenceLifecycle(self.reg, {"reviewer"})
        self.controller = AssuranceController(self.life)
        self.artifact = run_problem(example())
        self.now = datetime(2026, 1, 2, tzinfo=timezone.utc)

    def tearDown(self):
        self.reg.close()

    def add(self, name, deps=None, evidence=True, approve=True):
        self.reg.put(name, self.artifact, deps or {})
        if evidence:
            pin = digest(self.artifact)
            records = [{"researcher": "b", "institution": "lab-b",
                "artifact_digest": pin, "version": 1, "outcome": "REPRODUCED",
                "evidence_uri": "urn:test", "evidence_digest": "a" * 64}]
            manifest = {"artifact_digest": pin, "version": 1, "producer": "a",
                "issued_at": "2026-01-01T00:00:00Z",
                "expires_at": "2026-02-01T00:00:00Z",
                "reproductions": records, "evidence_sufficiency": "SUFFICIENT",
                "review": {"reviewer": "reviewer", "decision": "APPROVE",
                    "rationale": "fixture", "artifact_digest": pin, "version": 1,
                    "evidence_digest": digest(records)}}
            self.life.register(name, manifest)
        if approve:
            self.reg.review(name, True)

    def test_success_and_queue_release(self):
        self.add("a")
        self.add("b", {"a": digest(self.artifact)})
        self.assertEqual(self.controller.schedule(), ["a", "b"])
        results = self.controller.process_queue(now=self.now)
        self.assertTrue(all(r["status"] == "AUTHORIZED_METADATA_ACCEPTANCE" for r in results))
        self.assertEqual(self.life.queue(), [])
        self.assertFalse(results[0]["scientific_validation"])
        self.assertFalse(results[0]["authenticated_authority"])

    def test_missing_evidence_and_pending_review(self):
        self.add("a", evidence=False, approve=False)
        result = self.controller.evaluate("a", now=self.now, resolve=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertFalse(result["queue_resolved"])
        self.assertTrue(result["errors"])

    def test_expired_ancestor_blocks_descendant(self):
        self.add("a")
        self.add("b", {"a": digest(self.artifact)})
        result = self.controller.evaluate("b",
            now=datetime(2026, 2, 1, tzinfo=timezone.utc), resolve=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("evidence blocked: a", result["errors"])
        self.assertFalse(result["queue_resolved"])

    def test_budget_blocks_reproduction(self):
        self.add("a")
        result = AssuranceController(self.life, max_states=1).evaluate("a", now=self.now)
        self.assertEqual(result["status"], "BLOCKED")

    def test_stale_dependency_blocks(self):
        self.add("a")
        self.add("b", {"a": digest(self.artifact)})
        self.life.evaluate("a", now=datetime(2026, 2, 1, tzinfo=timezone.utc))
        result = self.controller.evaluate("b", now=self.now)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("stale: a", result["errors"])
        self.assertIn("stale: b", result["errors"])


if __name__ == "__main__":
    unittest.main()
