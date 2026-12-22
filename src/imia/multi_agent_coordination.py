"""Deterministic coordination of multi-agent mathematical research tasks.

This module allocates declared tasks to registered agent roles, checks task
dependencies and exact statement/source bindings, and reconciles agent reports.
It coordinates research; it does not establish mathematical truth.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

ROLES = frozenset({"RESEARCH", "MATHEMATICAL_REASONING", "PROOF_DECOMPOSITION",
    "COMPUTATIONAL_EXPERIMENT", "COUNTEREXAMPLE_RED_TEAM", "LEAN_FORMALIZATION",
    "INDEPENDENT_VERIFICATION"})
TASK_STATES = frozenset({"PROPOSED", "ASSIGNED", "BLOCKED", "IN_PROGRESS", "COMPLETED_RECORDED"})
REPORT_OUTCOMES = frozenset({"SUPPORTS", "CONTRADICTS", "INCONCLUSIVE", "COMPLETED", "FAILED"})
POLARITIES = frozenset({"SUPPORTS", "CONTRADICTS", "NEUTRAL"})


def _canonical(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _digest(v):
    return hashlib.sha256(_canonical(v)).hexdigest()


def _required(v, name):
    if not isinstance(v, str) or not v.strip():
        raise ValueError(name + " is required")


def _sha(v, name):
    if not isinstance(v, str) or not re.fullmatch(r"[0-9a-f]{64}", v):
        raise ValueError(name + " must be a lowercase SHA-256 digest")


@dataclass(frozen=True)
class ResearchAgent:
    agent_id: str
    role: str
    capabilities: tuple[str, ...]
    organization: str
    record_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self):
        _required(self.agent_id, "agent_id")
        _required(self.organization, "organization")
        if self.role not in ROLES:
            raise ValueError("unsupported agent role")
        if not self.capabilities or len(set(self.capabilities)) != len(self.capabilities):
            raise ValueError("agent capabilities must be nonempty and unique")
        for capability in self.capabilities:
            _required(capability, "capability")
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("agent digest mismatch")


@dataclass(frozen=True)
class ResearchTask:
    task_id: str
    problem_id: str
    candidate_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    required_role: str
    required_capability: str
    description: str
    dependency_ids: tuple[str, ...]
    record_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self):
        for name in ("task_id", "problem_id", "candidate_id", "statement_id",
                     "required_capability", "description"):
            _required(getattr(self, name), name)
        if self.required_role not in ROLES:
            raise ValueError("unsupported required role")
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        _sha(self.statement_sha256, "statement_sha256")
        _sha(self.source_sha256, "source_sha256")
        if len(set(self.dependency_ids)) != len(self.dependency_ids) or self.task_id in self.dependency_ids:
            raise ValueError("invalid task dependencies")
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("task digest mismatch")


@dataclass(frozen=True)
class AgentAssignment:
    assignment_id: str
    task_id: str
    agent_id: str
    assignment_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "assignment_sha256"}


@dataclass(frozen=True)
class AgentReport:
    report_id: str
    task_id: str
    agent_id: str
    outcome: str
    polarity: str
    evidence_sha256: str
    statement_sha256: str
    source_sha256: str
    summary: str
    record_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self):
        for name in ("report_id", "task_id", "agent_id", "summary"):
            _required(getattr(self, name), name)
        if self.outcome not in REPORT_OUTCOMES or self.polarity not in POLARITIES:
            raise ValueError("unsupported report outcome or polarity")
        for name in ("evidence_sha256", "statement_sha256", "source_sha256"):
            _sha(getattr(self, name), name)
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("agent report digest mismatch")


@dataclass(frozen=True)
class CoordinationRegistry:
    registry_id: str
    agents: tuple[ResearchAgent, ...]
    tasks: tuple[ResearchTask, ...]
    assignments: tuple[AgentAssignment, ...]
    reports: tuple[AgentReport, ...]
    registry_sha256: str


@dataclass(frozen=True)
class TaskCoordinationAssessment:
    task_id: str
    status: str
    assigned_agent_ids: tuple[str, ...]
    report_ids: tuple[str, ...]
    supporting_report_ids: tuple[str, ...]
    contradicting_report_ids: tuple[str, ...]
    unresolved_conflict: bool
    blockers: tuple[str, ...]
    assessment_sha256: str


@dataclass(frozen=True)
class CoordinationReport:
    report_id: str
    registry_id: str
    assessments: tuple[TaskCoordinationAssessment, ...]
    conflict_count: int
    blocked_task_count: int
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def _registry_digest(registry_id, agents, tasks, assignments, reports):
    return _digest({"registry_id": registry_id, "agents": [asdict(x) for x in agents],
        "tasks": [asdict(x) for x in tasks], "assignments": [asdict(x) for x in assignments],
        "reports": [asdict(x) for x in reports]})


def create_coordination_registry(registry_id):
    _required(registry_id, "registry_id")
    return CoordinationRegistry(registry_id, (), (), (), (),
        _registry_digest(registry_id, (), (), (), ()))


def validate_coordination_registry(registry):
    if not isinstance(registry, CoordinationRegistry):
        raise ValueError("CoordinationRegistry required")
    _required(registry.registry_id, "registry_id")
    agents, tasks, assignments, reports = {}, {}, {}, {}
    for item in registry.agents:
        item.validate()
        if item.agent_id in agents:
            raise ValueError("duplicate agent_id")
        agents[item.agent_id] = item
    for item in registry.tasks:
        item.validate()
        if item.task_id in tasks:
            raise ValueError("duplicate task_id")
        if any(dep not in tasks for dep in item.dependency_ids):
            raise ValueError("unknown or forward task dependency")
        tasks[item.task_id] = item
    for item in registry.assignments:
        _required(item.assignment_id, "assignment_id")
        if item.assignment_id in assignments:
            raise ValueError("duplicate assignment_id")
        task, agent = tasks.get(item.task_id), agents.get(item.agent_id)
        if task is None or agent is None:
            raise ValueError("assignment references unknown task or agent")
        if agent.role != task.required_role or task.required_capability not in agent.capabilities:
            raise ValueError("agent does not satisfy task role/capability")
        if item.assignment_sha256 != _digest(item.payload()):
            raise ValueError("assignment digest mismatch")
        assignments[item.assignment_id] = item
    for item in registry.reports:
        item.validate()
        if item.report_id in reports:
            raise ValueError("duplicate report_id")
        task, agent = tasks.get(item.task_id), agents.get(item.agent_id)
        if task is None or agent is None:
            raise ValueError("report references unknown task or agent")
        if not any(a.task_id == item.task_id and a.agent_id == item.agent_id for a in registry.assignments):
            raise ValueError("reporting agent was not assigned to task")
        if (item.statement_sha256, item.source_sha256) != (task.statement_sha256, task.source_sha256):
            raise ValueError("report statement/source binding mismatch")
        reports[item.report_id] = item
    expected = _registry_digest(registry.registry_id, registry.agents, registry.tasks,
                                registry.assignments, registry.reports)
    if registry.registry_sha256 != expected:
        raise ValueError("coordination registry digest mismatch")


def _replace_registry(registry, *, agents=None, tasks=None, assignments=None, reports=None):
    values = (registry.agents if agents is None else agents,
              registry.tasks if tasks is None else tasks,
              registry.assignments if assignments is None else assignments,
              registry.reports if reports is None else reports)
    result = CoordinationRegistry(registry.registry_id, *values,
        _registry_digest(registry.registry_id, *values))
    validate_coordination_registry(result)
    return result


def register_agent(registry, *, agent_id, role, capabilities, organization):
    validate_coordination_registry(registry)
    item = ResearchAgent(agent_id, role, tuple(capabilities), organization, "")
    item = ResearchAgent(**{**item.payload(), "record_sha256": _digest(item.payload())})
    item.validate()
    return _replace_registry(registry, agents=registry.agents + (item,))


def register_task(registry, *, task_id, problem_id, candidate_id, statement_id,
    statement_version, statement_sha256, source_sha256, required_role,
    required_capability, description, dependency_ids=()):
    validate_coordination_registry(registry)
    item = ResearchTask(task_id, problem_id, candidate_id, statement_id,
        statement_version, statement_sha256, source_sha256, required_role,
        required_capability, description, tuple(dependency_ids), "")
    item = ResearchTask(**{**item.payload(), "record_sha256": _digest(item.payload())})
    item.validate()
    return _replace_registry(registry, tasks=registry.tasks + (item,))


def assign_agent(registry, *, assignment_id, task_id, agent_id):
    validate_coordination_registry(registry)
    task = next((x for x in registry.tasks if x.task_id == task_id), None)
    agent = next((x for x in registry.agents if x.agent_id == agent_id), None)
    if task is None or agent is None:
        raise ValueError("unknown task or agent")
    if agent.role != task.required_role or task.required_capability not in agent.capabilities:
        raise ValueError("agent role/capability mismatch")
    item = AgentAssignment(assignment_id, task_id, agent_id, "")
    item = AgentAssignment(**{**item.payload(), "assignment_sha256": _digest(item.payload())})
    return _replace_registry(registry, assignments=registry.assignments + (item,))


def record_agent_report(registry, *, report_id, task_id, agent_id, outcome,
    polarity, evidence_sha256, statement_sha256, source_sha256, summary):
    validate_coordination_registry(registry)
    item = AgentReport(report_id, task_id, agent_id, outcome, polarity,
        evidence_sha256, statement_sha256, source_sha256, summary, "")
    item = AgentReport(**{**item.payload(), "record_sha256": _digest(item.payload())})
    item.validate()
    return _replace_registry(registry, reports=registry.reports + (item,))


def assess_coordination(report_id, registry, current_bindings):
    _required(report_id, "report_id")
    validate_coordination_registry(registry)
    rows = []
    completed = set()
    conflict_count = blocked_count = 0
    for task in registry.tasks:
        assigned = tuple(a.agent_id for a in registry.assignments if a.task_id == task.task_id)
        reports = [r for r in registry.reports if r.task_id == task.task_id]
        support = tuple(r.report_id for r in reports if r.polarity == "SUPPORTS")
        contradict = tuple(r.report_id for r in reports if r.polarity == "CONTRADICTS")
        blockers = []
        binding = current_bindings.get(task.statement_id)
        if binding != (task.statement_version, task.statement_sha256, task.source_sha256):
            blockers.append("STALE_STATEMENT_OR_SOURCE_BINDING")
        unresolved = bool(support and contradict)
        if unresolved:
            blockers.append("AGENT_REPORT_CONFLICT_REQUIRES_REVIEW")
        if not assigned:
            blockers.append("NO_COMPATIBLE_AGENT_ASSIGNED")
        if any(dep not in completed for dep in task.dependency_ids):
            blockers.append("DEPENDENCY_NOT_COMPLETED")
        if blockers:
            status = "BLOCKED"
            blocked_count += 1
        elif unresolved:
            status = "INCONCLUSIVE"
        elif reports and all(r.outcome in {"COMPLETED", "FAILED"} for r in reports):
            status = "COMPLETED_RECORDED"
            completed.add(task.task_id)
        elif reports:
            status = "IN_PROGRESS"
        else:
            status = "ASSIGNED"
        conflict_count += int(unresolved)
        provisional = TaskCoordinationAssessment(task.task_id, status, assigned,
            tuple(r.report_id for r in reports), support, contradict, unresolved,
            tuple(blockers), "")
        rows.append(TaskCoordinationAssessment(**{
            **asdict(provisional), "assessment_sha256": _digest(provisional.__dict__)
        }))
    provisional_report = CoordinationReport(report_id, registry.registry_id,
        tuple(rows), conflict_count, blocked_count, "")
    return CoordinationReport(**{
        **asdict(provisional_report), "report_sha256": _digest(asdict(provisional_report))
    })


def validate_coordination_report(report):
    if not isinstance(report, CoordinationReport):
        raise ValueError("CoordinationReport required")
    if report.proof_validity != "NOT_VERIFIED" or report.theorem_resolution != "NOT_ASSESSED" or report.claim_state_mutated:
        raise ValueError("coordination report cannot promote proof validity or mutate claims")
    for item in report.assessments:
        if item.status not in TASK_STATES:
            raise ValueError("unsupported task status")
        if _digest({**asdict(item), "assessment_sha256": ""}) != item.assessment_sha256:
            raise ValueError("task assessment digest mismatch")
    if report.conflict_count != sum(x.unresolved_conflict for x in report.assessments):
        raise ValueError("conflict count mismatch")
    if report.blocked_task_count != sum(x.status == "BLOCKED" for x in report.assessments):
        raise ValueError("blocked task count mismatch")
    if _digest({**asdict(report), "report_sha256": ""}) != report.report_sha256:
        raise ValueError("coordination report digest mismatch")
