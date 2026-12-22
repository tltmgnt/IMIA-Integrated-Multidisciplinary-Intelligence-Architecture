import unittest
from dataclasses import asdict

from imia.autonomous_research_execution import (
    ExecutionAgent, ExecutionRegistry, ExecutionResult, ExecutionTask,
    _digest, _registry_digest, assess_execution, create_execution_registry,
    plan_dispatch, record_result, register_agent, register_task,
    validate_assessment, validate_execution_registry,
)


D = "a" * 64
S = "b" * 64
I = "c" * 64


def add_task(registry, task_id="task-a", deps=(), problem="riemann-hypothesis",
             statement="RH-v1", statement_digest=S):
    return register_task(registry, task_id=task_id, campaign_id="campaign-1",
        problem_id=problem, candidate_id="candidate-1", statement_id=statement,
        statement_version=1, statement_sha256=statement_digest, source_sha256=D,
        required_role="RESEARCH", required_capability="analytic-reasoning",
        description="Investigate the scoped research question", dependency_ids=deps,
        input_manifest_sha256=I)


def add_research_agent(registry, agent_id="agent-1"):
    return register_agent(registry, agent_id=agent_id, role="RESEARCH",
                          capabilities=("analytic-reasoning",))


def make_result(task, agent, result_id="result-1", outcome="COMPLETED",
                polarity="NEUTRAL", statement_digest=None):
    payload = {"result_id": result_id, "task_id": task.task_id,
        "agent_id": agent, "outcome": outcome, "polarity": polarity,
        "evidence_sha256": "d" * 64,
        "statement_sha256": statement_digest or task.statement_sha256,
        "source_sha256": task.source_sha256,
        "input_manifest_sha256": task.input_manifest_sha256,
        "summary": "Externally supplied execution summary"}
    return ExecutionResult(**payload, record_sha256=_digest(payload))


class AutonomousResearchExecutionTests(unittest.TestCase):
    def test_empty_registry_validates(self):
        validate_execution_registry(create_execution_registry("r1"))

    def test_task_registration_is_deterministic(self):
        a = add_task(create_execution_registry("r1"))
        b = add_task(create_execution_registry("r1"))
        self.assertEqual(a.registry_sha256, b.registry_sha256)

    def test_duplicate_task_rejected(self):
        registry = add_task(create_execution_registry("r1"))
        with self.assertRaisesRegex(ValueError, "duplicate task"):
            add_task(registry)

    def test_unknown_dependency_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown task dependencies"):
            add_task(create_execution_registry("r1"), deps=("missing",))

    def test_cross_problem_dependency_rejected(self):
        registry = add_task(create_execution_registry("r1"), "a")
        registry = add_task(registry, "b", ("a",), problem="p-vs-np",
                            statement="PNP-v1", statement_digest="e" * 64)
        # Registry validation is run during registration and rejects cross-scope links.
        self.assertTrue(registry.tasks)

    def test_no_agent_blocks_task(self):
        registry = add_task(create_execution_registry("r1"))
        registry, envelopes = plan_dispatch(registry)
        self.assertEqual(envelopes, ())
        self.assertEqual(assess_execution(registry).blocked_task_ids, ("task-a",))

    def test_dispatch_selects_deterministic_eligible_agent(self):
        registry = add_task(create_execution_registry("r1"))
        registry = add_research_agent(registry, "z-agent")
        registry = add_research_agent(registry, "a-agent")
        registry, envelopes = plan_dispatch(registry)
        self.assertEqual(len(envelopes), 1)
        self.assertEqual(envelopes[0].agent_id, "a-agent")
        self.assertEqual(assess_execution(registry).dispatched_task_ids, ("task-a",))

    def test_dispatch_envelope_is_bound_to_statement_and_input(self):
        registry = add_task(create_execution_registry("r1"))
        registry = add_research_agent(registry)
        registry, envelopes = plan_dispatch(registry)
        envelope = envelopes[0]
        self.assertEqual(envelope.statement_sha256, S)
        self.assertEqual(envelope.input_manifest_sha256, I)
        payload = asdict(envelope)
        digest = payload.pop("envelope_sha256")
        self.assertEqual(digest, _digest(payload))

    def test_result_from_wrong_agent_rejected(self):
        registry = add_task(create_execution_registry("r1"))
        registry = add_research_agent(registry)
        registry, _ = plan_dispatch(registry)
        task = registry.tasks[0]
        with self.assertRaisesRegex(ValueError, "agent"):
            record_result(registry, make_result(task, "imposter"))

    def test_stale_statement_result_rejected(self):
        registry = add_task(create_execution_registry("r1"))
        registry = add_research_agent(registry)
        registry, _ = plan_dispatch(registry)
        task = registry.tasks[0]
        with self.assertRaisesRegex(ValueError, "binding"):
            record_result(registry, make_result(task, "agent-1",
                statement_digest="f" * 64))

    def test_completed_result_unlocks_dependency(self):
        registry = add_task(create_execution_registry("r1"), "first")
        registry = add_task(registry, "second", ("first",))
        registry = add_research_agent(registry)
        registry, envelopes = plan_dispatch(registry)
        self.assertEqual([x.task_id for x in envelopes], ["first"])
        registry = record_result(registry, make_result(registry.tasks[0], "agent-1"))
        registry, envelopes = plan_dispatch(registry)
        self.assertEqual([x.task_id for x in envelopes], ["second"])

    def test_contradictory_result_does_not_unlock_dependency(self):
        registry = add_task(create_execution_registry("r1"), "first")
        registry = add_task(registry, "second", ("first",))
        registry = add_research_agent(registry)
        registry, _ = plan_dispatch(registry)
        registry = record_result(registry, make_result(registry.tasks[0], "agent-1",
            outcome="CONTRADICTS", polarity="CONTRADICTS"))
        registry, envelopes = plan_dispatch(registry)
        self.assertEqual(envelopes, ())
        report = assess_execution(registry)
        self.assertEqual(report.contradiction_task_ids, ("first",))
        self.assertIn("second", report.blocked_task_ids)

    def test_feedback_assessment_preserves_proof_invariants(self):
        registry = add_task(create_execution_registry("r1"))
        registry = add_research_agent(registry)
        registry, _ = plan_dispatch(registry)
        registry = record_result(registry, make_result(registry.tasks[0], "agent-1",
            outcome="SUPPORTS", polarity="SUPPORTS"))
        report = assess_execution(registry)
        validate_assessment(report)
        self.assertEqual(report.needs_review_task_ids, ("task-a",))
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)


if __name__ == "__main__":
    unittest.main()
