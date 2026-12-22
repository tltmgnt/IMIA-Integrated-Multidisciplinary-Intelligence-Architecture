"""Unified read-only evaluation of mathematical discovery evidence.

This integration contract reconciles component snapshots against one exact
problem/candidate/statement/source binding. It measures recorded workflow
coverage and readiness only; it does not revalidate component artifacts,
execute research, or establish mathematical truth.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re

REQUIRED_COMPONENTS = (
    "CAMPAIGN_ORCHESTRATION",
    "RESEARCH_EXECUTION",
    "CROSS_PROBLEM_EVIDENCE",
    "REPRODUCIBILITY",
    "EXTERNAL_VALIDATION",
    "FORMAL_PROOF_REVIEW",
)
SNAPSHOT_STATES = frozenset({"COMPLETE", "PARTIAL", "BLOCKED", "INCONCLUSIVE", "FAILED", "NOT_STARTED"})
ADVERSE_OUTCOMES = frozenset({
    "CONTRADICTS", "REJECTED", "FAILED", "DIVERGENT", "INCONCLUSIVE",
    "BLOCKED", "NOT_REPRODUCED", "NOT_ASSESSED", "UNVERIFIED",
})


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
class DiscoveryBinding:
    problem_id: str
    claim_id: str
    candidate_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str

    def validate(self):
        for name in ("problem_id", "claim_id", "candidate_id", "statement_id"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        _sha(self.statement_sha256, "statement_sha256")
        _sha(self.source_sha256, "source_sha256")


@dataclass(frozen=True)
class DiscoveryComponentSnapshot:
    component: str
    state: str
    outcome: str
    candidate_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    component_record_sha256: str
    evidence_sha256: str
    blockers: tuple[str, ...]
    snapshot_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "snapshot_sha256"}

    def validate(self):
        if self.component not in REQUIRED_COMPONENTS:
            raise ValueError("unknown discovery component")
        if self.state not in SNAPSHOT_STATES:
            raise ValueError("unsupported snapshot state")
        for name in ("outcome", "candidate_id", "statement_id"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("snapshot statement_version must be positive")
        for name in ("statement_sha256", "source_sha256", "component_record_sha256", "evidence_sha256"):
            _sha(getattr(self, name), name)
        if not isinstance(self.blockers, tuple) or any(not isinstance(x, str) or not x.strip() for x in self.blockers):
            raise ValueError("blockers must be a tuple of non-empty strings")
        if self.snapshot_sha256 != _digest(self.payload()):
            raise ValueError("component snapshot digest mismatch")


@dataclass(frozen=True)
class DiscoveryEvaluation:
    evaluation_id: str
    binding: DiscoveryBinding
    snapshots: tuple[DiscoveryComponentSnapshot, ...]
    missing_components: tuple[str, ...]
    stale_components: tuple[str, ...]
    incomplete_components: tuple[str, ...]
    adverse_components: tuple[str, ...]
    blockers: tuple[str, ...]
    component_coverage: float
    workflow_completion: float
    decision: str
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    evaluation_sha256: str


def create_component_snapshot(*, component, state, outcome, binding,
                               component_record_sha256, evidence_sha256,
                               blockers=()):
    if not isinstance(binding, DiscoveryBinding):
        raise ValueError("DiscoveryBinding required")
    binding.validate()
    item = DiscoveryComponentSnapshot(
        component, state, outcome, binding.candidate_id, binding.statement_id,
        binding.statement_version, binding.statement_sha256, binding.source_sha256,
        component_record_sha256, evidence_sha256, tuple(blockers), "")
    result = DiscoveryComponentSnapshot(**{
        **item.payload(), "snapshot_sha256": _digest(item.payload())
    })
    result.validate()
    return result


def assess_mathematical_discovery(evaluation_id, binding, snapshots):
    _required(evaluation_id, "evaluation_id")
    if not isinstance(binding, DiscoveryBinding):
        raise ValueError("DiscoveryBinding required")
    binding.validate()
    items = tuple(snapshots)
    if len({x.component for x in items}) != len(items):
        raise ValueError("component snapshots must be unique")
    for item in items:
        item.validate()
    by_name = {x.component: x for x in items}
    missing, stale, incomplete, adverse, blockers = [], [], [], [], []
    for component in REQUIRED_COMPONENTS:
        item = by_name.get(component)
        if item is None:
            missing.append(component)
            blockers.append("MISSING_COMPONENT:" + component)
            continue
        exact = (item.candidate_id, item.statement_id, item.statement_version,
                 item.statement_sha256, item.source_sha256) == (
                 binding.candidate_id, binding.statement_id, binding.statement_version,
                 binding.statement_sha256, binding.source_sha256)
        if not exact:
            stale.append(component)
            blockers.append("STALE_BINDING:" + component)
        if item.state != "COMPLETE":
            incomplete.append(component)
            blockers.append("COMPONENT_" + item.state + ":" + component)
        if item.outcome.upper() in ADVERSE_OUTCOMES:
            adverse.append(component)
            blockers.append("ADVERSE_OUTCOME:" + component + ":" + item.outcome)
        blockers.extend(component + ":" + reason for reason in item.blockers)
    denominator = len(REQUIRED_COMPONENTS)
    coverage = sum(bool(x.evidence_sha256) for x in items) / denominator
    completion = sum(x.state == "COMPLETE" for x in items) / denominator
    decision = "INCOMPLETE_OR_BLOCKED"
    if not (missing or stale or incomplete or adverse or blockers):
        decision = "READY_FOR_FINAL_HUMAN_REVIEW"
    provisional = DiscoveryEvaluation(
        evaluation_id, binding, items, tuple(missing), tuple(stale),
        tuple(incomplete), tuple(adverse), tuple(blockers), coverage,
        completion, decision, "NOT_VERIFIED", "NOT_ASSESSED", False, "")
    return DiscoveryEvaluation(**{
        **asdict(provisional), "evaluation_sha256": _digest(asdict(provisional))
    })


def validate_discovery_evaluation(report):
    if not isinstance(report, DiscoveryEvaluation):
        raise ValueError("DiscoveryEvaluation required")
    report.binding.validate()
    if len({x.component for x in report.snapshots}) != len(report.snapshots):
        raise ValueError("duplicate component snapshots")
    for item in report.snapshots:
        item.validate()
    if report.decision not in {"READY_FOR_FINAL_HUMAN_REVIEW", "INCOMPLETE_OR_BLOCKED"}:
        raise ValueError("unsupported discovery decision")
    if (report.proof_validity != "NOT_VERIFIED" or
        report.theorem_resolution != "NOT_ASSESSED" or report.claim_state_mutated):
        raise ValueError("discovery evaluation cannot promote theorem state")
    if not (0 <= report.component_coverage <= 1 and 0 <= report.workflow_completion <= 1):
        raise ValueError("coverage metrics must be in [0, 1]")
    payload = {**asdict(report), "evaluation_sha256": ""}
    if _digest(payload) != report.evaluation_sha256:
        raise ValueError("discovery evaluation digest mismatch")
