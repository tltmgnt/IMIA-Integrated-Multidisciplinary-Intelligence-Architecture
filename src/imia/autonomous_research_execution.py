"""Dependency-aware research execution planning and feedback integration.

Prepares deterministic dispatch envelopes and reconciles externally supplied
reports. It does not launch agents, run experiments, execute Lean, or establish
mathematical truth.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import re

ROLES = frozenset({"RESEARCH", "MATHEMATICAL_REASONING", "PROOF_DECOMPOSITION",
    "COMPUTATIONAL_EXPERIMENT", "COUNTEREXAMPLE_RED_TEAM", "LEAN_FORMALIZATION",
    "INDEPENDENT_VERIFICATION"})
TASK_STATES = frozenset({"PROPOSED", "READY", "BLOCKED", "DISPATCHED",
                         "RESULT_RECORDED", "NEEDS_REVIEW", "INCONCLUSIVE", "FAILED"})
OUTCOMES = frozenset({"SUPPORTS", "CONTRADICTS", "INCONCLUSIVE", "FAILED", "COMPLETED"})
POLARITIES = frozenset({"SUPPORTS", "CONTRADICTS", "NEUTRAL"})


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value, name):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(name + " must be lowercase SHA-256")


@dataclass(frozen=True)
class ExecutionTask:
    task_id: str
    campaign_id: str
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
    input_manifest_sha256: str
    record_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self):
        for name in ("task_id", "campaign_id", "problem_id", "candidate_id",
                     "statement_id", "required_capability", "description"):
            _required(getattr(self, name), name)
        if self.required_role not in ROLES:
            raise ValueError("unsupported required role")
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        for name in ("statement_sha256", "source_sha256", "input_manifest_sha256"):
            _sha(getattr(self, name), name)
        if len(set(self.dependency_ids)) != len(self.dependency_ids) or self.task_id in self.dependency_ids:
            raise ValueError("invalid task dependencies")
        for item in self.dependency_ids:
            _required(item, "dependency_id")
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("task digest mismatch")


@dataclass(frozen=True)
class ExecutionAgent:
    agent_id: str
    role: str
    capabilities: tuple[str, ...]
    record_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self):
        _required(self.agent_id, "agent_id")
        if self.role not in ROLES or not self.capabilities:
            raise ValueError("agent role and capabilities are required")
        if len(set(self.capabilities)) != len(self.capabilities):
            raise ValueError("agent capabilities must be unique")
        for capability in self.capabilities:
            _required(capability, "capability")
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("agent digest mismatch")


@dataclass(frozen=True)
class ExecutionResult:
    result_id: str
    task_id: str
    agent_id: str
    outcome: str
    polarity: str
    evidence_sha256: str
    statement_sha256: str
    source_sha256: str
    input_manifest_sha256: str
    summary: str
    record_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self):
        for name in ("result_id", "task_id", "agent_id", "summary"):
            _required(getattr(self, name), name)
        if self.outcome not in OUTCOMES or self.polarity not in POLARITIES:
            raise ValueError("unsupported result outcome or polarity")
        for name in ("evidence_sha256", "statement_sha256", "source_sha256",
                     "input_manifest_sha256"):
            _sha(getattr(self, name), name)
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("result digest mismatch")


@dataclass(frozen=True)
class ExecutionRecord:
    task_id: str
    status: str
    assigned_agent_id: str
    result_id: str
    blockers: tuple[str, ...]
    record_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}


@dataclass(frozen=True)
class ExecutionRegistry:
    registry_id: str
    tasks: tuple[ExecutionTask, ...]
    agents: tuple[ExecutionAgent, ...]
    records: tuple[ExecutionRecord, ...]
    results: tuple[ExecutionResult, ...]
    registry_sha256: str


@dataclass(frozen=True)
class DispatchEnvelope:
    task_id: str
    agent_id: str
    role: str
    problem_id: str
    candidate_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    input_manifest_sha256: str
    dependency_result_ids: tuple[str, ...]
    instructions: str
    envelope_sha256: str


@dataclass(frozen=True)
class ExecutionAssessment:
    registry_id: str
    ready_task_ids: tuple[str, ...]
    blocked_task_ids: tuple[str, ...]
    dispatched_task_ids: tuple[str, ...]
    result_recorded_task_ids: tuple[str, ...]
    needs_review_task_ids: tuple[str, ...]
    contradiction_task_ids: tuple[str, ...]
    failed_task_ids: tuple[str, ...]
    inconclusive_task_ids: tuple[str, ...]
    assessment_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def _registry_digest(registry_id, tasks, agents, records, results):
    return _digest({"registry_id": registry_id,
        "tasks": [asdict(x) for x in tasks], "agents": [asdict(x) for x in agents],
        "records": [asdict(x) for x in records], "results": [asdict(x) for x in results]})


def _record(task_id, status, agent_id="", result_id="", blockers=()):
    provisional = ExecutionRecord(task_id, status, agent_id, result_id,
                                   tuple(blockers), "")
    return ExecutionRecord(**{**provisional.payload(),
                              "record_sha256": _digest(provisional.payload())})


def create_execution_registry(registry_id):
    _required(registry_id, "registry_id")
    return ExecutionRegistry(registry_id, (), (), (), (),
                             _registry_digest(registry_id, (), (), (), ()))


def validate_execution_registry(registry):
    if not isinstance(registry, ExecutionRegistry):
        raise ValueError("ExecutionRegistry required")
    _required(registry.registry_id, "registry_id")
    tasks, agents, records, results = {}, {}, {}, {}
    for item in registry.tasks:
        item.validate()
        if item.task_id in tasks:
            raise ValueError("duplicate task_id")
        tasks[item.task_id] = item
    for item in registry.agents:
        item.validate()
        if item.agent_id in agents:
            raise ValueError("duplicate agent_id")
        agents[item.agent_id] = item
    for task in registry.tasks:
        missing = set(task.dependency_ids) - set(tasks)
        if missing:
            raise ValueError("unknown task dependencies: " + ",".join(sorted(missing)))
        for dependency_id in task.dependency_ids:
            dependency = tasks[dependency_id]
            if (dependency.problem_id, dependency.statement_id,
                dependency.statement_version, dependency.statement_sha256,
                dependency.source_sha256) != (task.problem_id, task.statement_id,
                task.statement_version, task.statement_sha256, task.source_sha256):
                raise ValueError("dependency crosses problem or statement binding")
    _topological_order(tasks)
    for item in registry.results:
        item.validate()
        if item.result_id in results:
            raise ValueError("duplicate result_id")
        results[item.result_id] = item
    for item in registry.records:
        if item.task_id not in tasks or item.task_id in records:
            raise ValueError("unknown or duplicate execution record")
        if item.status not in TASK_STATES:
            raise ValueError("unsupported task state")
        if item.record_sha256 != _digest(item.payload()):
            raise ValueError("execution record digest mismatch")
        if item.assigned_agent_id and item.assigned_agent_id not in agents:
            raise ValueError("unknown assigned agent")
        if item.result_id and item.result_id not in results:
            raise ValueError("unknown result reference")
        records[item.task_id] = item
    for task_id, record in records.items():
        if record.result_id:
            result = results[record.result_id]
            if result.task_id != task_id or result.agent_id != record.assigned_agent_id:
                raise ValueError("result does not match execution record")
    if registry.registry_sha256 != _registry_digest(registry.registry_id,
        registry.tasks, registry.agents, registry.records, registry.results):
        raise ValueError("execution registry digest mismatch")


def _topological_order(tasks):
    indegree = {key: len(item.dependency_ids) for key, item in tasks.items()}
    children = {key: [] for key in tasks}
    for key, item in tasks.items():
        for dependency in item.dependency_ids:
            children[dependency].append(key)
    ready = sorted(key for key, count in indegree.items() if count == 0)
    order = []
    while ready:
        current = ready.pop(0)
        order.append(current)
        for child in sorted(children[current]):
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
                ready.sort()
    if len(order) != len(tasks):
        raise ValueError("task dependency cycle")
    return tuple(order)


def _replace(registry, *, tasks=None, agents=None, records=None, results=None):
    values = (registry.tasks if tasks is None else tuple(tasks),
              registry.agents if agents is None else tuple(agents),
              registry.records if records is None else tuple(records),
              registry.results if results is None else tuple(results))
    result = ExecutionRegistry(registry.registry_id, *values, "")
    result = ExecutionRegistry(registry.registry_id, *values,
                               _registry_digest(registry.registry_id, *values))
    validate_execution_registry(result)
    return result


def register_task(registry, *, task_id, campaign_id, problem_id, candidate_id,
                  statement_id, statement_version, statement_sha256, source_sha256,
                  required_role, required_capability, description, dependency_ids=(),
                  input_manifest_sha256):
    validate_execution_registry(registry)
    if any(x.task_id == task_id for x in registry.tasks):
        raise ValueError("duplicate task_id")
    provisional = ExecutionTask(task_id, campaign_id, problem_id, candidate_id,
        statement_id, statement_version, statement_sha256, source_sha256,
        required_role, required_capability, description, tuple(dependency_ids),
        input_manifest_sha256, "")
    task = ExecutionTask(**{**provisional.payload(),
                            "record_sha256": _digest(provisional.payload())})
    task.validate()
    return _replace(registry, tasks=registry.tasks + (task,))


def register_agent(registry, *, agent_id, role, capabilities):
    validate_execution_registry(registry)
    if any(x.agent_id == agent_id for x in registry.agents):
        raise ValueError("duplicate agent_id")
    provisional = ExecutionAgent(agent_id, role, tuple(capabilities), "")
    agent = ExecutionAgent(**{**provisional.payload(),
                              "record_sha256": _digest(provisional.payload())})
    agent.validate()
    return _replace(registry, agents=registry.agents + (agent,))


def _completed(records):
    return {key for key, item in records.items()
            if item.status == "RESULT_RECORDED" and item.result_id}


def plan_dispatch(registry):
    """Create deterministic envelopes for dependency-ready tasks; no agent is launched."""
    validate_execution_registry(registry)
    tasks = {x.task_id: x for x in registry.tasks}
    agents = {x.agent_id: x for x in registry.agents}
    records = {x.task_id: x for x in registry.records}
    results = {x.result_id: x for x in registry.results}
    completed = _completed(records)
    envelopes = []
    updated = dict(records)
    for task_id in _topological_order(tasks):
        task = tasks[task_id]
        prior = records.get(task_id)
        if prior and prior.status in {"DISPATCHED", "RESULT_RECORDED", "NEEDS_REVIEW",
                                      "INCONCLUSIVE", "FAILED"}:
            continue
        blockers = tuple(sorted(dep for dep in task.dependency_ids if dep not in completed))
        if blockers:
            updated[task_id] = _record(task_id, "BLOCKED",
                prior.assigned_agent_id if prior else "", blockers=blockers)
            continue
        eligible = [a for a in registry.agents
                    if a.role == task.required_role and task.required_capability in a.capabilities]
        if not eligible:
            updated[task_id] = _record(task_id, "BLOCKED", blockers=("NO_ELIGIBLE_AGENT",))
            continue
        agent = sorted(eligible, key=lambda x: x.agent_id)[0]
        dependency_results = tuple(sorted(records[d].result_id for d in task.dependency_ids))
        payload = {"task_id": task.task_id, "agent_id": agent.agent_id,
            "role": agent.role, "problem_id": task.problem_id,
            "candidate_id": task.candidate_id, "statement_id": task.statement_id,
            "statement_version": task.statement_version,
            "statement_sha256": task.statement_sha256, "source_sha256": task.source_sha256,
            "input_manifest_sha256": task.input_manifest_sha256,
            "dependency_result_ids": dependency_results,
            "instructions": task.description}
        envelopes.append(DispatchEnvelope(**payload, envelope_sha256=_digest(payload)))
        updated[task_id] = _record(task_id, "DISPATCHED", agent.agent_id)
    new_records = tuple(updated[key] for key in sorted(updated))
    return _replace(registry, records=new_records), tuple(envelopes)


def record_result(registry, result):
    """Reconcile an externally produced result against the exact dispatched task."""
    validate_execution_registry(registry)
    result.validate()
    tasks = {x.task_id: x for x in registry.tasks}
    records = {x.task_id: x for x in registry.records}
    task = tasks.get(result.task_id)
    record = records.get(result.task_id)
    if task is None or record is None or record.status != "DISPATCHED":
        raise ValueError("task must have an active dispatch record")
    if record.assigned_agent_id != result.agent_id:
        raise ValueError("result agent does not match dispatch")
    expected = (task.statement_sha256, task.source_sha256, task.input_manifest_sha256)
    actual = (result.statement_sha256, result.source_sha256, result.input_manifest_sha256)
    if actual != expected:
        raise ValueError("result statement, source, or input binding mismatch")
    if result.result_id in {x.result_id for x in registry.results}:
        raise ValueError("duplicate result_id")
    status = {"SUPPORTS": "NEEDS_REVIEW", "CONTRADICTS": "NEEDS_REVIEW",
              "INCONCLUSIVE": "INCONCLUSIVE", "FAILED": "FAILED",
              "COMPLETED": "RESULT_RECORDED"}[result.outcome]
    new_record = _record(task.task_id, status, record.assigned_agent_id, result.result_id)
    return _replace(registry, records=tuple(new_record if x.task_id == task.task_id else x
        for x in registry.records), results=registry.results + (result,))


def assess_execution(registry):
    validate_execution_registry(registry)
    records = {x.task_id: x for x in registry.records}
    def ids(status):
        return tuple(sorted(key for key, value in records.items() if value.status == status))
    contradictions = tuple(sorted(key for key, record in records.items()
        if record.result_id and next(x for x in registry.results
           if x.result_id == record.result_id).outcome == "CONTRADICTS"))
    provisional = ExecutionAssessment(registry.registry_id, ids("READY"), ids("BLOCKED"),
        ids("DISPATCHED"), ids("RESULT_RECORDED"), ids("NEEDS_REVIEW"),
        contradictions, ids("FAILED"), ids("INCONCLUSIVE"), "")
    return ExecutionAssessment(**{**asdict(provisional),
                                  "assessment_sha256": _digest(asdict(provisional))})


def validate_assessment(assessment):
    if assessment.proof_validity != "NOT_VERIFIED" or assessment.theorem_resolution != "NOT_ASSESSED" or assessment.claim_state_mutated:
        raise ValueError("execution assessment cannot promote proof status")
    payload = asdict(assessment)
    payload["assessment_sha256"] = ""
    if assessment.assessment_sha256 != _digest(payload):
        raise ValueError("assessment digest mismatch")
