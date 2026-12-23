import unittest
from imia.autonomous_scientific_campaign_orchestrator import (
    ArtifactReference, CampaignState, ScientificCampaignOrchestrator,
    TaskKind, TaskState,
)


def artifact(name="a"):
    return ArtifactReference(name, "a" * 64, "provenance:" + name)


class CampaignOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.engine = ScientificCampaignOrchestrator()
        self.campaign = self.engine.create_campaign("c1", "Does mechanism X explain Y?")
        self.engine.start_campaign("c1")

    def finish(self, task_id):
        self.engine.start_task("c1", task_id)
        task = self.engine.complete_task("c1", task_id, artifact(task_id))
        if task.state == TaskState.AWAITING_REVIEW:
            self.engine.approve_task("c1", task_id, "reviewer-1", "decision-1")

    def test_campaign_has_ten_stages(self):
        self.assertEqual(len(self.campaign.tasks), 10)

    def test_pipeline_starts_with_question(self):
        self.assertEqual(self.campaign.tasks["research_question"].state, TaskState.READY)

    def test_duplicate_campaign_rejected(self):
        with self.assertRaises(ValueError):
            self.engine.create_campaign("c1", "duplicate")

    def test_blank_campaign_id_rejected(self):
        with self.assertRaises(ValueError):
            self.engine.create_campaign(" ", "question")

    def test_blank_question_rejected(self):
        with self.assertRaises(ValueError):
            self.engine.create_campaign("c2", " ")

    def test_unknown_campaign_rejected(self):
        with self.assertRaises(KeyError):
            self.engine.get_campaign("missing")

    def test_unknown_task_rejected(self):
        with self.assertRaises(KeyError):
            self.engine.start_task("c1", "missing")

    def test_cannot_start_before_campaign(self):
        engine = ScientificCampaignOrchestrator()
        engine.create_campaign("draft", "question")
        with self.assertRaises(ValueError):
            engine.start_task("draft", "research_question")

    def test_dependency_gate(self):
        with self.assertRaises(ValueError):
            self.engine.start_task("c1", "hypothesis")

    def test_task_start_and_complete(self):
        self.finish("research_question")
        self.assertEqual(self.campaign.tasks["research_question"].state, TaskState.COMPLETED)

    def test_artifact_digest_validation(self):
        self.engine.start_task("c1", "research_question")
        bad = ArtifactReference("bad", "not-a-digest", "source")
        with self.assertRaises(ValueError):
            self.engine.complete_task("c1", "research_question", bad)

    def test_artifact_requires_provenance(self):
        self.engine.start_task("c1", "research_question")
        bad = ArtifactReference("id", "a" * 64, " ")
        with self.assertRaises(ValueError):
            self.engine.complete_task("c1", "research_question", bad)

    def test_external_experiment_flag(self):
        spec = self.campaign.tasks["experiment"].spec
        self.assertTrue(spec.external_execution_required)

    def test_claim_decision_requires_review(self):
        spec = self.campaign.tasks["claim_decision"].spec
        self.assertTrue(spec.human_review_required)

    def test_review_required_task_waits(self):
        for task_id in ("research_question", "hypothesis", "theory", "prediction",
                        "experiment", "observation", "replication", "anomaly_investigation"):
            self.finish(task_id)
        self.engine.start_task("c1", "evidence_reconciliation")
        result = self.engine.complete_task("c1", "evidence_reconciliation", artifact())
        self.assertEqual(result.state, TaskState.AWAITING_REVIEW)

    def test_review_approval_requires_identity_and_reference(self):
        for task_id in ("research_question", "hypothesis", "theory", "prediction",
                        "experiment", "observation", "replication", "anomaly_investigation"):
            self.finish(task_id)
        self.engine.start_task("c1", "evidence_reconciliation")
        self.engine.complete_task("c1", "evidence_reconciliation", artifact())
        with self.assertRaises(ValueError):
            self.engine.approve_task("c1", "evidence_reconciliation", "", "ref")

    def test_review_rejection_blocks_task(self):
        for task_id in ("research_question", "hypothesis", "theory", "prediction",
                        "experiment", "observation", "replication", "anomaly_investigation"):
            self.finish(task_id)
        self.engine.start_task("c1", "evidence_reconciliation")
        self.engine.complete_task("c1", "evidence_reconciliation", artifact())
        result = self.engine.reject_task("c1", "evidence_reconciliation", "r1", "d1", "insufficient")
        self.assertEqual(result.state, TaskState.BLOCKED)

    def test_pause_prevents_task_start(self):
        self.engine.pause_campaign("c1")
        with self.assertRaises(ValueError):
            self.engine.start_task("c1", "research_question")

    def test_resume_restores_active_state(self):
        self.engine.pause_campaign("c1")
        self.engine.resume_campaign("c1")
        self.assertEqual(self.campaign.state, CampaignState.ACTIVE)

    def test_failure_fails_campaign(self):
        self.engine.start_task("c1", "research_question")
        self.engine.fail_task("c1", "research_question", "external executor failed")
        self.assertEqual(self.campaign.state, CampaignState.FAILED)

    def test_audit_chain_valid(self):
        self.assertTrue(self.engine.audit_is_valid("c1"))

    def test_audit_detects_tampering(self):
        self.campaign.audit[0] = self.campaign.audit[0].__class__(
            0, "ALTERED", None, "b" * 64, "0" * 64, "c" * 64
        )
        self.assertFalse(self.engine.audit_is_valid("c1"))

    def test_completed_stage_unlocks_next(self):
        self.finish("research_question")
        self.assertEqual(self.campaign.tasks["hypothesis"].state, TaskState.READY)

    def test_campaign_not_completed_on_prediction_alone(self):
        for task_id in ("research_question", "hypothesis", "theory", "prediction"):
            self.finish(task_id)
        self.assertNotEqual(self.campaign.state, CampaignState.COMPLETED)


if __name__ == "__main__":
    unittest.main()
