"""Synthetic tests for multi-agent mathematical research coordination."""
import unittest
from dataclasses import replace

from imia.multi_agent_coordination import (
    assign_agent, assess_coordination, create_coordination_registry,
    record_agent_report, register_agent, register_task,
    validate_coordination_registry, validate_coordination_report,
)

H, S, E1, E2 = "a"*64, "b"*64, "c"*64, "d"*64
BIND = {"RH-v1": (1, H, S)}


class MultiAgentCoordinationTests(unittest.TestCase):
    def setUp(self):
        r = create_coordination_registry("coord-1")
        r = register_agent(r, agent_id="agent-1", role="RESEARCH",
            capabilities=("literature_review",), organization="lab-a")
        r = register_task(r, task_id="task-1", problem_id="riemann",
            candidate_id="candidate-1", statement_id="RH-v1",
            statement_version=1, statement_sha256=H, source_sha256=S,
            required_role="RESEARCH", required_capability="literature_review",
            description="Review known approaches.")
        self.registry = assign_agent(r, assignment_id="assign-1",
            task_id="task-1", agent_id="agent-1")

    def report(self, registry=None, **kw):
        args = dict(report_id="report-1", task_id="task-1", agent_id="agent-1",
            outcome="COMPLETED", polarity="SUPPORTS", evidence_sha256=E1,
            statement_sha256=H, source_sha256=S, summary="Synthetic report.")
        args.update(kw)
        return record_agent_report(registry or self.registry, **args)

    def test_create_registry(self):
        self.assertEqual(self.registry.registry_id, "coord-1")

    def test_register_compatible_agent_and_task(self):
        validate_coordination_registry(self.registry)
        self.assertEqual(len(self.registry.agents), 1)

    def test_assignment_checks_role_and_capability(self):
        with self.assertRaises(ValueError):
            assign_agent(self.registry, assignment_id="bad", task_id="task-1", agent_id="missing")

    def test_task_without_assignment_is_blocked(self):
        r = create_coordination_registry("empty")
        r = register_task(r, task_id="t", problem_id="p", candidate_id="c",
            statement_id="RH-v1", statement_version=1, statement_sha256=H,
            source_sha256=S, required_role="RESEARCH",
            required_capability="literature_review", description="Task.")
        self.assertEqual(assess_coordination("r", r, BIND).assessments[0].status, "BLOCKED")

    def test_matching_report_completes_recorded_task(self):
        r = self.report()
        self.assertEqual(assess_coordination("r", r, BIND).assessments[0].status, "COMPLETED_RECORDED")

    def test_conflicting_agent_reports_detect_conflict(self):
        r = self.report()
        r = self.report(r, report_id="report-2", polarity="CONTRADICTS",
            outcome="INCONCLUSIVE", evidence_sha256=E2)
        a = assess_coordination("r", r, BIND).assessments[0]
        self.assertTrue(a.unresolved_conflict)
        self.assertEqual(a.status, "BLOCKED")

    def test_stale_binding_blocks_task(self):
        a = assess_coordination("r", self.registry, {"RH-v1": (2, E1, S)}).assessments[0]
        self.assertIn("STALE_STATEMENT_OR_SOURCE_BINDING", a.blockers)

    def test_dependency_must_be_completed(self):
        r = register_task(self.registry, task_id="task-2", problem_id="riemann",
            candidate_id="candidate-1", statement_id="RH-v1",
            statement_version=1, statement_sha256=H, source_sha256=S,
            required_role="RESEARCH", required_capability="literature_review",
            description="Dependent task.", dependency_ids=("task-1",))
        r = assign_agent(r, assignment_id="assign-2", task_id="task-2", agent_id="agent-1")
        a = assess_coordination("r", r, BIND).assessments[1]
        self.assertIn("DEPENDENCY_NOT_COMPLETED", a.blockers)

    def test_reject_unknown_dependency(self):
        with self.assertRaises(ValueError):
            register_task(self.registry, task_id="task-x", problem_id="p",
                candidate_id="c", statement_id="RH-v1", statement_version=1,
                statement_sha256=H, source_sha256=S, required_role="RESEARCH",
                required_capability="literature_review", description="Bad.",
                dependency_ids=("missing",))

    def test_report_requires_assignment(self):
        with self.assertRaises(ValueError):
            record_agent_report(self.registry, report_id="orphan", task_id="task-1",
                agent_id="unassigned", outcome="COMPLETED", polarity="SUPPORTS",
                evidence_sha256=E1, statement_sha256=H, source_sha256=S, summary="Orphan.")

    def test_report_statement_binding_is_exact(self):
        with self.assertRaises(ValueError):
            self.report(statement_sha256=E1)

    def test_registry_and_report_integrity(self):
        r = self.report()
        validate_coordination_registry(r)
        report = assess_coordination("r", r, BIND)
        validate_coordination_report(report)
        with self.assertRaises(ValueError):
            validate_coordination_report(replace(report, theorem_resolution="PROVEN"))


if __name__ == "__main__":
    unittest.main()
