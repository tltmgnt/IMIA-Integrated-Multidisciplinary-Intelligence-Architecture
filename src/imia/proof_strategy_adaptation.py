"""Evidence-aware proof-strategy planning and adaptation.

Ranks explicitly registered strategies against proof obligations and recorded
execution/research outcomes. Recommendations are planning artifacts only:
this module does not search for proofs, execute Lean, or validate mathematics.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

STRATEGY_STATES = frozenset({"PROPOSED", "ACTIVE", "BLOCKED", "FAILED", "SUPERSEDED"})
OUTCOMES = frozenset({"UNTRIED", "PROMISING", "FAILED", "INCONCLUSIVE", "COMPLETED_RECORDED"})
EVIDENCE_POLARITIES = frozenset({"SUPPORTS", "CONTRADICTS", "NEUTRAL"})


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value: object, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value: object, name: str) -> None:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(name + " must be a lowercase SHA-256 digest")


@dataclass(frozen=True)
class ProofStrategy:
    strategy_id: str
    problem_id: str
    candidate_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    obligation_ids: tuple[str, ...]
    method: str
    description: str
    parent_strategy_ids: tuple[str, ...]
    supersedes_strategy_id: str
    record_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self):
        for name in ("strategy_id", "problem_id", "candidate_id", "statement_id", "method", "description"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        _sha(self.statement_sha256, "statement_sha256")
        _sha(self.source_sha256, "source_sha256")
        if not self.obligation_ids or len(set(self.obligation_ids)) != len(self.obligation_ids):
            raise ValueError("strategy requires unique proof obligation IDs")
        for item in self.obligation_ids:
            _required(item, "obligation_id")
        if len(set(self.parent_strategy_ids)) != len(self.parent_strategy_ids):
            raise ValueError("parent strategy IDs must be unique")
        if self.supersedes_strategy_id and self.supersedes_strategy_id not in self.parent_strategy_ids:
            raise ValueError("superseded strategy must be an explicit parent")
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("strategy record digest mismatch")


@dataclass(frozen=True)
class StrategyObservation:
    observation_id: str
    strategy_id: str
    obligation_id: str
    outcome: str
    evidence_polarity: str
    evidence_sha256: str
    resource_units: float
    description: str
    record_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self):
        for name in ("observation_id", "strategy_id", "obligation_id", "description"):
            _required(getattr(self, name), name)
        if self.outcome not in OUTCOMES or self.evidence_polarity not in EVIDENCE_POLARITIES:
            raise ValueError("unsupported observation outcome or polarity")
        _sha(self.evidence_sha256, "evidence_sha256")
        if isinstance(self.resource_units, bool) or not isinstance(self.resource_units, (int, float)) or self.resource_units <= 0:
            raise ValueError("resource_units must be positive")
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("observation record digest mismatch")


@dataclass(frozen=True)
class StrategyRegistry:
    registry_id: str
    strategies: tuple[ProofStrategy, ...]
    observations: tuple[StrategyObservation, ...]
    registry_sha256: str


@dataclass(frozen=True)
class StrategyRecommendation:
    strategy_id: str
    status: str
    score: float
    coverage_ratio: float
    supporting_observation_ids: tuple[str, ...]
    contradicting_observation_ids: tuple[str, ...]
    failed_observation_ids: tuple[str, ...]
    unresolved_contradiction: bool
    blockers: tuple[str, ...]
    rationale: tuple[str, ...]
    recommendation_sha256: str


@dataclass(frozen=True)
class StrategyAdaptationReport:
    report_id: str
    registry_id: str
    recommendations: tuple[StrategyRecommendation, ...]
    selected_strategy_id: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def _registry_digest(registry_id, strategies, observations):
    return _digest({"registry_id": registry_id,
                    "strategies": [asdict(x) for x in strategies],
                    "observations": [asdict(x) for x in observations]})


def create_strategy_registry(registry_id: str) -> StrategyRegistry:
    _required(registry_id, "registry_id")
    return StrategyRegistry(registry_id, (), (), _registry_digest(registry_id, (), ()))


def validate_strategy_registry(registry: StrategyRegistry) -> None:
    if not isinstance(registry, StrategyRegistry):
        raise ValueError("StrategyRegistry required")
    _required(registry.registry_id, "registry_id")
    known = {}
    for item in registry.strategies:
        item.validate()
        if item.strategy_id in known:
            raise ValueError("duplicate strategy_id")
        for parent_id in item.parent_strategy_ids:
            if parent_id not in known:
                raise ValueError("unknown or forward parent strategy")
            parent = known[parent_id]
            if (parent.problem_id, parent.candidate_id) != (item.problem_id, item.candidate_id):
                raise ValueError("parent strategy belongs to another candidate")
        if item.supersedes_strategy_id:
            parent = known[item.supersedes_strategy_id]
            if parent.statement_id != item.statement_id:
                raise ValueError("supersession statement mismatch")
        known[item.strategy_id] = item
    seen = set()
    for item in registry.observations:
        item.validate()
        if item.observation_id in seen:
            raise ValueError("duplicate observation_id")
        strategy = known.get(item.strategy_id)
        if strategy is None:
            raise ValueError("observation references unknown strategy")
        if item.obligation_id not in strategy.obligation_ids:
            raise ValueError("observation references an obligation outside strategy scope")
        seen.add(item.observation_id)
    if registry.registry_sha256 != _registry_digest(registry.registry_id, registry.strategies, registry.observations):
        raise ValueError("strategy registry digest mismatch")


def register_strategy(registry: StrategyRegistry, *, strategy_id: str,
    problem_id: str, candidate_id: str, statement_id: str,
    statement_version: int, statement_sha256: str, source_sha256: str,
    obligation_ids: Iterable[str], method: str, description: str,
    parent_strategy_ids: Iterable[str] = (), supersedes_strategy_id: str = "") -> StrategyRegistry:
    validate_strategy_registry(registry)
    item = ProofStrategy(strategy_id, problem_id, candidate_id, statement_id,
        statement_version, statement_sha256, source_sha256, tuple(obligation_ids),
        method, description, tuple(parent_strategy_ids), supersedes_strategy_id, "")
    item = ProofStrategy(**{**item.payload(), "record_sha256": _digest(item.payload())})
    item.validate()
    strategies = registry.strategies + (item,)
    result = StrategyRegistry(registry.registry_id, strategies, registry.observations,
                              _registry_digest(registry.registry_id, strategies, registry.observations))
    validate_strategy_registry(result)
    return result


def record_strategy_observation(registry: StrategyRegistry, *, observation_id: str,
    strategy_id: str, obligation_id: str, outcome: str, evidence_polarity: str,
    evidence_sha256: str, resource_units: float, description: str) -> StrategyRegistry:
    validate_strategy_registry(registry)
    strategy = next((x for x in registry.strategies if x.strategy_id == strategy_id), None)
    if strategy is None:
        raise ValueError("unknown strategy_id")
    item = StrategyObservation(observation_id, strategy_id, obligation_id, outcome,
        evidence_polarity, evidence_sha256, resource_units, description, "")
    item = StrategyObservation(**{**item.payload(), "record_sha256": _digest(item.payload())})
    item.validate()
    observations = registry.observations + (item,)
    result = StrategyRegistry(registry.registry_id, registry.strategies, observations,
                              _registry_digest(registry.registry_id, registry.strategies, observations))
    validate_strategy_registry(result)
    return result


def adapt_proof_strategies(report_id: str, registry: StrategyRegistry,
    current_bindings: dict[str, tuple[int, str, str]],
    available_obligation_ids: Iterable[str]) -> StrategyAdaptationReport:
    _required(report_id, "report_id")
    validate_strategy_registry(registry)
    available = set(available_obligation_ids)
    superseded = {x.supersedes_strategy_id for x in registry.strategies if x.supersedes_strategy_id}
    rows = []
    for strategy in registry.strategies:
        binding = current_bindings.get(strategy.statement_id)
        stale = binding != (strategy.statement_version, strategy.statement_sha256, strategy.source_sha256)
        in_scope = set(strategy.obligation_ids)
        missing = sorted(in_scope - available)
        obs = [x for x in registry.observations if x.strategy_id == strategy.strategy_id]
        supports = [x for x in obs if x.evidence_polarity == "SUPPORTS" and x.outcome in {"PROMISING", "COMPLETED_RECORDED"}]
        contradicts = [x for x in obs if x.evidence_polarity == "CONTRADICTS"]
        failed = [x for x in obs if x.outcome == "FAILED"]
        covered = {x.obligation_id for x in supports}
        coverage = len(covered & available) / len(in_scope) if in_scope else 0.0
        blockers = []
        if stale: blockers.append("STALE_STATEMENT_OR_SOURCE_BINDING")
        if missing: blockers.append("UNKNOWN_OR_UNAVAILABLE_PROOF_OBLIGATIONS")
        if strategy.strategy_id in superseded: blockers.append("STRATEGY_SUPERSEDED")
        if contradicts: blockers.append("CONTRADICTING_EVIDENCE_RECORDED")
        if not supports: blockers.append("NO_PROMISING_OR_COMPLETED_SUPPORTING_OBSERVATION")
        if stale or missing or strategy.strategy_id in superseded:
            status = "BLOCKED"
        elif contradicts and supports:
            status = "INCONCLUSIVE"
        elif contradicts:
            status = "CHALLENGED"
        elif failed and not supports:
            status = "FAILED"
        elif supports:
            status = "PROMISING"
        else:
            status = "UNTRIED"
        # Transparent heuristic: coverage and supporting observations, penalized
        # by failed/contradicting observations and recorded resource consumption.
        resources = sum(x.resource_units for x in obs)
        score = max(0.0, min(1.0, coverage + 0.1 * len(supports)
                    - 0.15 * len(contradicts) - 0.1 * len(failed)
                    - 0.01 * resources))
        rationale = (
            "Score is a planning heuristic over caller-recorded observations, not a probability of proof.",
            "Proof-obligation coverage counts only current supporting observations.",
        )
        provisional = StrategyRecommendation(strategy.strategy_id, status, round(score, 8),
            round(coverage, 8), tuple(x.observation_id for x in supports),
            tuple(x.observation_id for x in contradicts),
            tuple(x.observation_id for x in failed), bool(supports and contradicts),
            tuple(blockers), rationale, "")
        rows.append(StrategyRecommendation(**{
            **asdict(provisional), "recommendation_sha256": _digest(provisional.__dict__)
        }))
    # Deterministic ranking: eligible/promising first, then score, coverage, ID.
    rank = {"PROMISING": 0, "UNTRIED": 1, "INCONCLUSIVE": 2, "CHALLENGED": 3, "FAILED": 4, "BLOCKED": 5}
    rows.sort(key=lambda x: (rank[x.status], -x.score, -x.coverage_ratio, x.strategy_id))
    selected = next((x.strategy_id for x in rows if x.status == "PROMISING"), "")
    provisional_report = StrategyAdaptationReport(report_id, registry.registry_id,
        tuple(rows), selected, "")
    report = StrategyAdaptationReport(**{
        **asdict(provisional_report), "report_sha256": _digest(asdict(provisional_report))
    })
    return report


def validate_strategy_adaptation_report(report: StrategyAdaptationReport) -> None:
    if not isinstance(report, StrategyAdaptationReport):
        raise ValueError("StrategyAdaptationReport required")
    if report.proof_validity != "NOT_VERIFIED" or report.theorem_resolution != "NOT_ASSESSED" or report.claim_state_mutated:
        raise ValueError("strategy report cannot promote proof validity or mutate claims")
    ids = [x.strategy_id for x in report.recommendations]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate strategy recommendation")
    for item in report.recommendations:
        if item.status not in {"PROMISING", "UNTRIED", "INCONCLUSIVE", "CHALLENGED", "FAILED", "BLOCKED"}:
            raise ValueError("unsupported recommendation status")
        if _digest({**asdict(item), "recommendation_sha256": ""}) != item.recommendation_sha256:
            raise ValueError("recommendation digest mismatch")
    expected = next((x.strategy_id for x in report.recommendations if x.status == "PROMISING"), "")
    if report.selected_strategy_id != expected:
        raise ValueError("selected strategy does not match deterministic recommendation")
    if _digest({**asdict(report), "report_sha256": ""}) != report.report_sha256:
        raise ValueError("strategy report digest mismatch")
