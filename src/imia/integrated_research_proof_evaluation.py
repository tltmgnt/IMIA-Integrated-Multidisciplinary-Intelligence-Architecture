"""Read-only integration of mathematical research and proof-evidence stages.

This layer reconciles component assessment snapshots against one exact candidate,
statement, and source binding. It reports workflow coverage and blockers only;
it does not independently validate component artifacts or mathematical truth.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re

REQUIRED_COMPONENTS = (
    "STRUCTURAL_DECOMPOSITION", "HYPOTHESIS_EVOLUTION",
    "PROOF_STRATEGY_ADAPTATION", "AGENT_COORDINATION",
    "COMPUTATIONAL_EXECUTION", "LEAN_KERNEL_ATTESTATION",
    "INDEPENDENT_REPLAY", "MATHEMATICAL_REVIEW", "EXTERNAL_PROOF_AUDIT",
)
COMPONENT_STATES = frozenset({"RECORDED_COMPLETE", "IN_PROGRESS", "BLOCKED",
                              "FAILED", "NOT_STARTED", "INCONCLUSIVE"})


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
class ResearchProofBinding:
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
class ComponentEvidence:
    component: str
    state: str
    candidate_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    evidence_sha256: str
    blockers: tuple[str, ...] = ()
    record_sha256: str = ""

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self):
        if self.component not in REQUIRED_COMPONENTS:
            raise ValueError("unknown component")
        if self.state not in COMPONENT_STATES:
            raise ValueError("unsupported component state")
        for name in ("candidate_id", "statement_id"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("component statement_version must be positive")
        for name in ("statement_sha256", "source_sha256", "evidence_sha256"):
            _sha(getattr(self, name), name)
        if any(not isinstance(x, str) or not x.strip() for x in self.blockers):
            raise ValueError("blockers must be non-empty strings")
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("component evidence digest mismatch")


@dataclass(frozen=True)
class IntegratedResearchProofAssessment:
    workflow_id: str
    binding: ResearchProofBinding
    component_assessments: tuple[ComponentEvidence, ...]
    missing_components: tuple[str, ...]
    stale_components: tuple[str, ...]
    blockers: tuple[str, ...]
    evidence_coverage: float
    workflow_completion: float
    decision: str
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    report_sha256: str


def make_component_evidence(*, component, state, binding, evidence_sha256, blockers=()):
    if not isinstance(binding, ResearchProofBinding):
        raise ValueError("ResearchProofBinding required")
    item = ComponentEvidence(component, state, binding.candidate_id,
        binding.statement_id, binding.statement_version, binding.statement_sha256,
        binding.source_sha256, evidence_sha256, tuple(blockers), "")
    item.validate() if item.record_sha256 else None
    return ComponentEvidence(**{**item.payload(), "record_sha256": _digest(item.payload())})


def assess_integrated_research_proof(workflow_id, binding, component_evidence):
    _required(workflow_id, "workflow_id")
    if not isinstance(binding, ResearchProofBinding):
        raise ValueError("ResearchProofBinding required")
    binding.validate()
    items = tuple(component_evidence)
    if len({x.component for x in items}) != len(items):
        raise ValueError("component assessments must be unique")
    for item in items:
        item.validate()
    by_name = {x.component: x for x in items}
    missing = tuple(x for x in REQUIRED_COMPONENTS if x not in by_name)
    stale = []
    blockers = []
    for name in missing:
        blockers.append("MISSING_COMPONENT:" + name)
    for name in REQUIRED_COMPONENTS:
        item = by_name.get(name)
        if item is None:
            continue
        exact = (item.candidate_id, item.statement_id, item.statement_version,
                 item.statement_sha256, item.source_sha256) == (
                 binding.candidate_id, binding.statement_id, binding.statement_version,
                 binding.statement_sha256, binding.source_sha256)
        if not exact:
            stale.append(name)
            blockers.append("STALE_BINDING:" + name)
        if item.state != "RECORDED_COMPLETE":
            blockers.append("COMPONENT_" + item.state + ":" + name)
        blockers.extend(name + ":" + reason for reason in item.blockers)
    complete = sum(x.state == "RECORDED_COMPLETE" for x in items)
    evidence_count = sum(bool(x.evidence_sha256) for x in items)
    denominator = len(REQUIRED_COMPONENTS)
    completion = complete / denominator
    coverage = evidence_count / denominator
    decision = "INCOMPLETE_OR_BLOCKED"
    if not missing and not stale and not blockers and complete == denominator:
        decision = "READY_FOR_FINAL_HUMAN_REVIEW"
    provisional = IntegratedResearchProofAssessment(
        workflow_id, binding, items, missing, tuple(stale), tuple(blockers),
        coverage, completion, decision, "NOT_VERIFIED", "NOT_ASSESSED", False, "")
    return IntegratedResearchProofAssessment(**{
        **asdict(provisional), "report_sha256": _digest(asdict(provisional))
    })


def validate_integrated_research_proof_assessment(report):
    if not isinstance(report, IntegratedResearchProofAssessment):
        raise ValueError("IntegratedResearchProofAssessment required")
    report.binding.validate()
    for item in report.component_assessments:
        item.validate()
    if report.proof_validity != "NOT_VERIFIED" or report.theorem_resolution != "NOT_ASSESSED" or report.claim_state_mutated:
        raise ValueError("integrated assessment cannot promote theorem state")
    if report.decision not in {"READY_FOR_FINAL_HUMAN_REVIEW", "INCOMPLETE_OR_BLOCKED"}:
        raise ValueError("unsupported integrated decision")
    if report.evidence_coverage < 0 or report.evidence_coverage > 1 or report.workflow_completion < 0 or report.workflow_completion > 1:
        raise ValueError("coverage values must be in [0, 1]")
    if _digest({**asdict(report), "report_sha256": ""}) != report.report_sha256:
        raise ValueError("integrated assessment digest mismatch")
