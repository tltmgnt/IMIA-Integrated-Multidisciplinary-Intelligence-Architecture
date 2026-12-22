"""Evidence-aware continuous research optimization and strategy adaptation.

Ranks registered research actions and selects a budget-constrained portfolio.
Scores are transparent planning heuristics, not probabilities or proof claims.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import re

POLARITIES = frozenset({"SUPPORTS", "CONTRADICTS", "NEUTRAL"})
OUTCOMES = frozenset({"PROMISING", "FAILED", "INCONCLUSIVE", "COMPLETED_RECORDED"})
REPRO = frozenset({"NOT_REPRODUCED", "REPRODUCED", "DIVERGENT", "INCONCLUSIVE", "BLOCKED"})
ACTION_DIMENSIONS = (\n    "research_relevance", "uncertainty_reduction",\n    "dependency_readiness", "execution_feasibility", "exploration_value",\n)\nWEIGHTS = {
    "research_relevance": 0.25,
    "uncertainty_reduction": 0.20,
    "reproducibility": 0.20,
    "dependency_readiness": 0.15,
    "execution_feasibility": 0.10,
    "exploration_value": 0.10,
}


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


def _unit(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(name + " must be finite and in [0, 1]")


@dataclass(frozen=True)
class ResearchAction:
    action_id: str
    problem_id: str
    candidate_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    action_type: str
    description: str
    resource_units: float
    research_relevance: float
    uncertainty_reduction: float
    dependency_readiness: float
    execution_feasibility: float
    exploration_value: float
    dependencies: tuple[str, ...]
    record_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self):
        for name in ("action_id", "problem_id", "candidate_id", "statement_id", "action_type", "description"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        _sha(self.statement_sha256, "statement_sha256")
        _sha(self.source_sha256, "source_sha256")
        if isinstance(self.resource_units, bool) or not isinstance(self.resource_units, (int, float)) or not math.isfinite(self.resource_units) or self.resource_units <= 0:
            raise ValueError("resource_units must be finite and positive")
        for name in WEIGHTS:
            _unit(getattr(self, name), name)
        if len(set(self.dependencies)) != len(self.dependencies) or self.action_id in self.dependencies:
            raise ValueError("dependencies must be unique and cannot self-reference")
        for item in self.dependencies:
            _required(item, "dependency action ID")
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("action digest mismatch")


@dataclass(frozen=True)
class ResearchObservation:
    observation_id: str
    action_id: str
    statement_sha256: str
    source_sha256: str
    outcome: str
    polarity: str
    reproducibility: str
    evidence_sha256: str
    note: str
    record_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self):
        for name in ("observation_id", "action_id", "note"):
            _required(getattr(self, name), name)
        _sha(self.statement_sha256, "statement_sha256")
        _sha(self.source_sha256, "source_sha256")
        _sha(self.evidence_sha256, "evidence_sha256")
        if self.outcome not in OUTCOMES or self.polarity not in POLARITIES or self.reproducibility not in REPRO:
            raise ValueError("unsupported observation classification")
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("observation digest mismatch")


@dataclass(frozen=True)
class ResearchOptimizationRegistry:
    registry_id: str
    actions: tuple[ResearchAction, ...]
    observations: tuple[ResearchObservation, ...]
    registry_sha256: str


@dataclass(frozen=True)
class ActionRecommendation:
    action_id: str
    status: str
    raw_score: float
    efficiency_score: float
    reproducibility_score: float
    contradiction_penalty: float
    observation_count: int
    blockers: tuple[str, ...]
    rationale: tuple[str, ...]
    recommendation_sha256: str


@dataclass(frozen=True)
class OptimizationReport:
    report_id: str
    registry_id: str
    budget_units: float
    recommendations: tuple[ActionRecommendation, ...]
    selected_action_ids: tuple[str, ...]
    allocated_units: float
    unallocated_units: float
    policy_weights: tuple[tuple[str, float], ...]
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def _registry_digest(registry_id, actions, observations):
    return _digest({"registry_id": registry_id,
                    "actions": [asdict(x) for x in actions],
                    "observations": [asdict(x) for x in observations]})


def create_registry(registry_id):
    _required(registry_id, "registry_id")
    return ResearchOptimizationRegistry(registry_id, (), (),
                                        _registry_digest(registry_id, (), ()))


def validate_registry(registry):
    if not isinstance(registry, ResearchOptimizationRegistry):
        raise ValueError("ResearchOptimizationRegistry required")
    _required(registry.registry_id, "registry_id")
    actions = {x.action_id: x for x in registry.actions}
    if len(actions) != len(registry.actions):
        raise ValueError("duplicate action ID")
    for action in registry.actions:
        action.validate()
        if (action.problem_id, action.candidate_id, action.statement_id) == ("", "", ""):
            raise ValueError("invalid action binding")
        if any(dep not in actions for dep in action.dependencies):
            raise ValueError("unknown dependency action")
        for dep in action.dependencies:
            parent = actions[dep]
            if (parent.problem_id, parent.candidate_id, parent.statement_sha256) != (
                action.problem_id, action.candidate_id, action.statement_sha256):
                raise ValueError("dependency crosses candidate or statement scope")
    # Detect dependency cycles.
    visiting, visited = set(), set()
    def visit(action_id):
        if action_id in visiting:
            raise ValueError("dependency cycle")
        if action_id in visited:
            return
        visiting.add(action_id)
        for dep in actions[action_id].dependencies:
            visit(dep)
        visiting.remove(action_id)
        visited.add(action_id)
    for action_id in sorted(actions):
        visit(action_id)
    seen = set()
    for observation in registry.observations:
        observation.validate()
        if observation.observation_id in seen:
            raise ValueError("duplicate observation ID")
        action = actions.get(observation.action_id)
        if action is None:
            raise ValueError("observation references unknown action")
        if (observation.statement_sha256, observation.source_sha256) != (
            action.statement_sha256, action.source_sha256):
            raise ValueError("observation has stale statement/source binding")
        seen.add(observation.observation_id)
    if registry.registry_sha256 != _registry_digest(registry.registry_id, registry.actions, registry.observations):
        raise ValueError("registry digest mismatch")


def _replace(registry, actions=None, observations=None):
    a = registry.actions if actions is None else tuple(actions)
    o = registry.observations if observations is None else tuple(observations)
    result = ResearchOptimizationRegistry(registry.registry_id, a, o,
                                          _registry_digest(registry.registry_id, a, o))
    validate_registry(result)
    return result


def register_action(registry, *, action_id, problem_id, candidate_id, statement_id,
                    statement_version, statement_sha256, source_sha256, action_type,
                    description, resource_units, research_relevance,
                    uncertainty_reduction, dependency_readiness,
                    execution_feasibility, exploration_value, dependencies=()):
    validate_registry(registry)
    item = ResearchAction(action_id, problem_id, candidate_id, statement_id,
        statement_version, statement_sha256, source_sha256, action_type, description,
        resource_units, research_relevance, uncertainty_reduction,
        dependency_readiness, execution_feasibility, exploration_value,
        tuple(dependencies), "")
    action = ResearchAction(**{**item.payload(), "record_sha256": _digest(item.payload())})
    action.validate()
    return _replace(registry, actions=registry.actions + (action,))


def record_observation(registry, *, observation_id, action_id, outcome, polarity,
                       reproducibility, evidence_sha256, note):
    validate_registry(registry)
    action = next((x for x in registry.actions if x.action_id == action_id), None)
    if action is None:
        raise ValueError("unknown action_id")
    item = ResearchObservation(observation_id, action_id, action.statement_sha256,
        action.source_sha256, outcome, polarity, reproducibility, evidence_sha256, note, "")
    observation = ResearchObservation(**{**item.payload(), "record_sha256": _digest(item.payload())})
    observation.validate()
    return _replace(registry, observations=registry.observations + (observation,))


def optimize_research(report_id, registry, *, budget_units, completed_action_ids=(),
                      current_bindings=None):
    _required(report_id, "report_id")
    validate_registry(registry)
    if isinstance(budget_units, bool) or not isinstance(budget_units, (int, float)) or not math.isfinite(budget_units) or budget_units < 0:
        raise ValueError("budget_units must be finite and non-negative")
    completed = set(completed_action_ids)
    actions = {x.action_id: x for x in registry.actions}
    if not completed.issubset(actions):
        raise ValueError("unknown completed action ID")
    bindings = current_bindings or {}
    recommendations = []
    for action in registry.actions:
        obs = [x for x in registry.observations if x.action_id == action.action_id]
        support = [x for x in obs if x.polarity == "SUPPORTS" and x.outcome in {"PROMISING", "COMPLETED_RECORDED"}]
        contradictions = [x for x in obs if x.polarity == "CONTRADICTS"]
        failed = [x for x in obs if x.outcome == "FAILED"]
        reproducibility_values = [x.reproducibility for x in obs]
        if "DIVERGENT" in reproducibility_values:
            repro_score = 0.0
        elif "REPRODUCED" in reproducibility_values:
            repro_score = 1.0
        elif "NOT_REPRODUCED" in reproducibility_values:
            repro_score = 0.25
        else:
            repro_score = 0.5
        contradiction_penalty = min(1.0, len(contradictions) / max(1, len(obs)))
        values = {k: getattr(action, k) for k in WEIGHTS}
        values["reproducibility"] = repro_score
        raw = max(0.0, sum(WEIGHTS[k] * values[k] for k in WEIGHTS) - 0.25 * contradiction_penalty)
        efficiency = raw / action.resource_units
        blockers = []
        expected = bindings.get(action.statement_id)
        if expected is not None and expected != (action.statement_version, action.statement_sha256, action.source_sha256):
            blockers.append("STALE_STATEMENT_OR_SOURCE_BINDING")
        if action.action_id in completed:
            blockers.append("ACTION_ALREADY_COMPLETED")
        missing_deps = sorted(set(action.dependencies) - completed)
        if missing_deps:
            blockers.append("DEPENDENCIES_NOT_COMPLETED:" + ",".join(missing_deps))
        if contradictions:
            blockers.append("CONTRADICTING_EVIDENCE_REQUIRES_REVIEW")
        if any(x.reproducibility in {"DIVERGENT", "INCONCLUSIVE", "BLOCKED"} for x in obs):
            blockers.append("REPRODUCIBILITY_UNRESOLVED")
        if failed and not support:
            blockers.append("ONLY_FAILED_OUTCOMES_RECORDED")
        if blockers:
            status = "BLOCKED_OR_REVIEW_REQUIRED"
        elif support and repro_score == 1.0:
            status = "EVIDENCE_BACKED_EXPLOIT"
        elif not obs:
            status = "EXPLORATION_CANDIDATE"
        else:
            status = "CONDITIONAL_CANDIDATE"
        rationale = (
            "weighted planning score; not a probability of success",
            "reproducibility and contradiction evidence affect eligibility",
            "resource efficiency is score divided by declared resource units",
        )
        provisional = ActionRecommendation(action.action_id, status, round(raw, 8),
            round(efficiency, 8), repro_score, contradiction_penalty, len(obs),
            tuple(blockers), rationale, "")
        recommendations.append(ActionRecommendation(**{
            **asdict(provisional), "recommendation_sha256": _digest(asdict(provisional))
        }))
    eligible = [x for x in recommendations if x.status in {"EVIDENCE_BACKED_EXPLOIT", "EXPLORATION_CANDIDATE", "CONDITIONAL_CANDIDATE"}]
    eligible.sort(key=lambda x: (-x.efficiency_score, -x.raw_score, x.action_id))
    selected, spent = [], 0.0
    for row in eligible:
        cost = actions[row.action_id].resource_units
        if spent + cost <= budget_units:
            selected.append(row.action_id)
            spent += cost
    provisional = OptimizationReport(report_id, registry.registry_id, float(budget_units),
        tuple(sorted(recommendations, key=lambda x: x.action_id)), tuple(selected),
        round(spent, 8), round(float(budget_units) - spent, 8),
        tuple(sorted(WEIGHTS.items())), "", "NOT_VERIFIED", "NOT_ASSESSED", False)
    return OptimizationReport(**{**asdict(provisional),
                                 "report_sha256": _digest(asdict(provisional))})


def validate_optimization_report(report):
    if not isinstance(report, OptimizationReport):
        raise ValueError("OptimizationReport required")
    if report.proof_validity != "NOT_VERIFIED" or report.theorem_resolution != "NOT_ASSESSED" or report.claim_state_mutated:
        raise ValueError("optimization cannot promote theorem proof state")
    if report.allocated_units > report.budget_units or report.unallocated_units < 0:
        raise ValueError("budget allocation invariant violated")
    for row in report.recommendations:
        payload = {**asdict(row), "recommendation_sha256": ""}
        if _digest(payload) != row.recommendation_sha256:
            raise ValueError("recommendation digest mismatch")
    payload = {**asdict(report), "report_sha256": ""}
    if _digest(payload) != report.report_sha256:
        raise ValueError("optimization report digest mismatch")
