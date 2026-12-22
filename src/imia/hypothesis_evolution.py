"""Evidence-linked hypothesis evolution and contradiction assessment.

This module organizes competing mathematical hypotheses and evidence relations.
It preserves rejected/superseded hypotheses and never promotes a hypothesis to
a theorem or changes a registered claim's proof state.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

HYPOTHESIS_STATES = frozenset({
    "PROPOSED", "UNDER_TEST", "SUPPORTED", "CHALLENGED",
    "INCONCLUSIVE", "REJECTED", "SUPERSEDED",
})
EVIDENCE_POLARITIES = frozenset({"SUPPORTS", "CONTRADICTS", "NEUTRAL"})
EVIDENCE_STATUSES = frozenset({"RECORDED", "WITHDRAWN"})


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
class MathematicalHypothesis:
    hypothesis_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    candidate_id: str
    text: str
    parent_hypothesis_ids: tuple[str, ...]
    supersedes_hypothesis_id: str
    record_sha256: str

    def payload(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self) -> None:
        for name in ("hypothesis_id", "problem_id", "statement_id",
                     "candidate_id", "text"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be a positive integer")
        _sha(self.statement_sha256, "statement_sha256")
        _sha(self.source_sha256, "source_sha256")
        if len(set(self.parent_hypothesis_ids)) != len(self.parent_hypothesis_ids):
            raise ValueError("parent hypothesis IDs must be unique")
        if self.supersedes_hypothesis_id and self.supersedes_hypothesis_id not in self.parent_hypothesis_ids:
            raise ValueError("superseded hypothesis must be an explicit parent")
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("hypothesis record digest mismatch")


@dataclass(frozen=True)
class HypothesisEvidence:
    evidence_id: str
    hypothesis_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    polarity: str
    evidence_kind: str
    evidence_sha256: str
    description: str
    status: str
    record_sha256: str

    def payload(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self) -> None:
        for name in ("evidence_id", "hypothesis_id", "problem_id",
                     "statement_id", "evidence_kind", "description"):
            _required(getattr(self, name), name)
        if self.polarity not in EVIDENCE_POLARITIES:
            raise ValueError("unsupported evidence polarity")
        if self.status not in EVIDENCE_STATUSES:
            raise ValueError("unsupported evidence status")
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        for name in ("statement_sha256", "source_sha256", "evidence_sha256"):
            _sha(getattr(self, name), name)
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("evidence record digest mismatch")


@dataclass(frozen=True)
class HypothesisRegistry:
    registry_id: str
    hypotheses: tuple[MathematicalHypothesis, ...]
    evidence: tuple[HypothesisEvidence, ...]
    registry_sha256: str


@dataclass(frozen=True)
class HypothesisAssessment:
    hypothesis_id: str
    state: str
    supporting_evidence_ids: tuple[str, ...]
    contradicting_evidence_ids: tuple[str, ...]
    neutral_evidence_ids: tuple[str, ...]
    unresolved_contradiction: bool
    stale_evidence_ids: tuple[str, ...]
    blockers: tuple[str, ...]
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False
    assessment_sha256: str = ""


@dataclass(frozen=True)
class HypothesisEvolutionReport:
    report_id: str
    registry_id: str
    assessments: tuple[HypothesisAssessment, ...]
    hypothesis_count: int
    unresolved_contradiction_count: int
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def _registry_digest(registry_id: str, hypotheses: tuple, evidence: tuple) -> str:
    return _digest({
        "registry_id": registry_id,
        "hypotheses": [asdict(x) for x in hypotheses],
        "evidence": [asdict(x) for x in evidence],
    })


def create_hypothesis_registry(registry_id: str) -> HypothesisRegistry:
    _required(registry_id, "registry_id")
    hypotheses: tuple = ()
    evidence: tuple = ()
    return HypothesisRegistry(registry_id, hypotheses, evidence,
                              _registry_digest(registry_id, hypotheses, evidence))


def validate_hypothesis_registry(registry: HypothesisRegistry) -> None:
    if not isinstance(registry, HypothesisRegistry):
        raise ValueError("HypothesisRegistry required")
    _required(registry.registry_id, "registry_id")
    hypotheses = {}
    for item in registry.hypotheses:
        item.validate()
        if item.hypothesis_id in hypotheses:
            raise ValueError("duplicate hypothesis_id")
        for parent_id in item.parent_hypothesis_ids:
            if parent_id not in hypotheses:
                raise ValueError("unknown or forward parent hypothesis")
            parent = hypotheses[parent_id]
            if parent.problem_id != item.problem_id or parent.candidate_id != item.candidate_id:
                raise ValueError("parent hypothesis belongs to a different candidate")
        if item.supersedes_hypothesis_id:
            old = hypotheses[item.supersedes_hypothesis_id]
            if old.statement_id != item.statement_id or old.statement_version > item.statement_version:
                raise ValueError("invalid supersession binding")
        hypotheses[item.hypothesis_id] = item
    evidence_ids = set()
    for item in registry.evidence:
        item.validate()
        if item.evidence_id in evidence_ids:
            raise ValueError("duplicate evidence_id")
        hypothesis = hypotheses.get(item.hypothesis_id)
        if hypothesis is None:
            raise ValueError("evidence references unknown hypothesis")
        if (item.problem_id, item.statement_id, item.statement_version,
            item.statement_sha256, item.source_sha256) != (
            hypothesis.problem_id, hypothesis.statement_id,
            hypothesis.statement_version, hypothesis.statement_sha256,
            hypothesis.source_sha256):
            raise ValueError("evidence binding does not match hypothesis")
        evidence_ids.add(item.evidence_id)
    if registry.registry_sha256 != _registry_digest(
        registry.registry_id, registry.hypotheses, registry.evidence
    ):
        raise ValueError("registry digest mismatch")


def add_hypothesis(
    registry: HypothesisRegistry, *, hypothesis_id: str, problem_id: str,
    statement_id: str, statement_version: int, statement_sha256: str,
    source_sha256: str, candidate_id: str, text: str,
    parent_hypothesis_ids: Iterable[str] = (),
    supersedes_hypothesis_id: str = "",
) -> HypothesisRegistry:
    validate_hypothesis_registry(registry)
    item = MathematicalHypothesis(
        hypothesis_id, problem_id, statement_id, statement_version,
        statement_sha256, source_sha256, candidate_id, text,
        tuple(parent_hypothesis_ids), supersedes_hypothesis_id, "",
    )
    item = MathematicalHypothesis(**{
        **item.payload(), "record_sha256": _digest(item.payload())
    })
    item.validate()
    updated = HypothesisRegistry(
        registry.registry_id, registry.hypotheses + (item,),
        registry.evidence,
        _registry_digest(registry.registry_id, registry.hypotheses + (item,), registry.evidence),
    )
    validate_hypothesis_registry(updated)
    return updated


def add_hypothesis_evidence(
    registry: HypothesisRegistry, *, evidence_id: str, hypothesis_id: str,
    polarity: str, evidence_kind: str, evidence_sha256: str,
    description: str,
) -> HypothesisRegistry:
    validate_hypothesis_registry(registry)
    hypothesis = next((x for x in registry.hypotheses if x.hypothesis_id == hypothesis_id), None)
    if hypothesis is None:
        raise ValueError("unknown hypothesis_id")
    item = HypothesisEvidence(
        evidence_id, hypothesis_id, hypothesis.problem_id,
        hypothesis.statement_id, hypothesis.statement_version,
        hypothesis.statement_sha256, hypothesis.source_sha256,
        polarity, evidence_kind, evidence_sha256, description, "RECORDED", "",
    )
    item = HypothesisEvidence(**{
        **item.payload(), "record_sha256": _digest(item.payload())
    })
    item.validate()
    updated = HypothesisRegistry(
        registry.registry_id, registry.hypotheses,
        registry.evidence + (item,),
        _registry_digest(registry.registry_id, registry.hypotheses, registry.evidence + (item,)),
    )
    validate_hypothesis_registry(updated)
    return updated


def assess_hypothesis_evolution(
    report_id: str, registry: HypothesisRegistry,
    current_bindings: dict[str, tuple[int, str, str]],
) -> HypothesisEvolutionReport:
    _required(report_id, "report_id")
    validate_hypothesis_registry(registry)
    if not isinstance(current_bindings, dict):
        raise ValueError("current_bindings must be a mapping")
    rows = []
    superseded = {x.supersedes_hypothesis_id for x in registry.hypotheses
                  if x.supersedes_hypothesis_id}
    for hypothesis in registry.hypotheses:
        bound = current_bindings.get(hypothesis.statement_id)
        stale = []
        support, contradict, neutral = [], [], []
        blockers = []
        if bound != (hypothesis.statement_version, hypothesis.statement_sha256,
                     hypothesis.source_sha256):
            blockers.append("HYPOTHESIS_STATEMENT_OR_SOURCE_BINDING_STALE")
        for item in registry.evidence:
            if item.hypothesis_id != hypothesis.hypothesis_id or item.status != "RECORDED":
                continue
            if bound != (item.statement_version, item.statement_sha256, item.source_sha256):
                stale.append(item.evidence_id)
                continue
            if item.polarity == "SUPPORTS":
                support.append(item.evidence_id)
            elif item.polarity == "CONTRADICTS":
                contradict.append(item.evidence_id)
            else:
                neutral.append(item.evidence_id)
        unresolved = bool(support and contradict)
        if hypothesis.hypothesis_id in superseded:
            state = "SUPERSEDED"
        elif stale:
            state = "INCONCLUSIVE"
            blockers.append("STALE_EVIDENCE_EXCLUDED")
        elif support and contradict:
            state = "INCONCLUSIVE"
            blockers.append("CONFLICTING_SUPPORT_AND_CONTRADICTION")
        elif contradict:
            state = "CHALLENGED"
        elif support:
            state = "SUPPORTED"
        else:
            state = "PROPOSED"
            blockers.append("NO_CURRENT_SUPPORTING_OR_CONTRADICTING_EVIDENCE")
        provisional = HypothesisAssessment(
            hypothesis.hypothesis_id, state, tuple(support), tuple(contradict),
            tuple(neutral), unresolved, tuple(stale), tuple(blockers),
        )
        rows.append(HypothesisAssessment(**{
            **asdict(provisional), "assessment_sha256": _digest(asdict(provisional))
        }))
    assessments = tuple(rows)
    unresolved_count = sum(x.unresolved_contradiction for x in assessments)
    provisional_report = HypothesisEvolutionReport(
        report_id, registry.registry_id, assessments, len(assessments),
        unresolved_count, "",
    )
    report = HypothesisEvolutionReport(**{
        **asdict(provisional_report),
        "report_sha256": _digest(asdict(provisional_report)),
    })
    return report


def validate_hypothesis_evolution_report(report: HypothesisEvolutionReport) -> None:
    if not isinstance(report, HypothesisEvolutionReport):
        raise ValueError("HypothesisEvolutionReport required")
    if (report.proof_validity != "NOT_VERIFIED" or
        report.theorem_resolution != "NOT_ASSESSED" or report.claim_state_mutated):
        raise ValueError("hypothesis assessment cannot change proof or claim state")
    if report.hypothesis_count != len(report.assessments):
        raise ValueError("hypothesis count mismatch")
    for item in report.assessments:
        if item.state not in HYPOTHESIS_STATES:
            raise ValueError("unsupported hypothesis state")
        if item.proof_validity != "NOT_VERIFIED" or item.theorem_resolution != "NOT_ASSESSED" or item.claim_state_mutated:
            raise ValueError("hypothesis proof-state invariant violated")
        if _digest({**asdict(item), "assessment_sha256": ""}) != item.assessment_sha256:
            raise ValueError("hypothesis assessment digest mismatch")
    if report.unresolved_contradiction_count != sum(x.unresolved_contradiction for x in report.assessments):
        raise ValueError("unresolved contradiction count mismatch")
    if _digest({**asdict(report), "report_sha256": ""}) != report.report_sha256:
        raise ValueError("hypothesis report digest mismatch")
