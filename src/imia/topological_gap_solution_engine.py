"""Topological gap-to-solution planning for mathematical research.

This module compares a declared current mathematical state with a target state,
emits explicit structural gaps and research obligations, and ranks proposed
actions. It measures declared structural/evidence coverage; it does not prove
mathematical claims or infer theorem truth from a score.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

_SHA = re.compile(r"^[0-9a-f]{64}$")
_GAP_KINDS = {"MISSING_NODE", "MISSING_EDGE", "MISSING_ASSUMPTION",
              "UNRESOLVED_OBLIGATION", "MISSING_EVIDENCE"}
_OBLIGATION_STATES = {"OPEN", "IN_PROGRESS", "VERIFIED", "REJECTED", "INCONCLUSIVE"}


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value, name):
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")


def _unit(value, name, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(name + " must be numeric")
    if not 0.0 <= value <= 1.0 or (positive and value <= 0.0):
        raise ValueError(name + " must be in [0, 1]")


@dataclass(frozen=True, order=True)
class MathNode:
    node_id: str
    node_type: str
    label: str
    statement_sha256: str
    assumptions: tuple[str, ...] = ()

    def validate(self):
        for name in ("node_id", "node_type", "label"):
            _required(getattr(self, name), name)
        _sha(self.statement_sha256, "statement_sha256")
        if len(set(self.assumptions)) != len(self.assumptions):
            raise ValueError("duplicate node assumption")
        for item in self.assumptions:
            _required(item, "assumption")
        return self


@dataclass(frozen=True, order=True)
class MathEdge:
    source_id: str
    target_id: str
    relation: str
    evidence_required: bool = True

    def validate(self):
        for name in ("source_id", "target_id", "relation"):
            _required(getattr(self, name), name)
        if self.source_id == self.target_id:
            raise ValueError("self-loop edges are not supported")
        if not isinstance(self.evidence_required, bool):
            raise ValueError("evidence_required must be boolean")
        return self


@dataclass(frozen=True)
class MathematicalState:
    state_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    nodes: tuple[MathNode, ...]
    edges: tuple[MathEdge, ...]
    declared_assumptions: tuple[str, ...] = ()
    evidence_ids: tuple[str, ...] = ()
    verified_obligation_ids: tuple[str, ...] = ()

    def validate(self):
        for name in ("state_id", "problem_id", "statement_id"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        _sha(self.statement_sha256, "statement_sha256")
        if not isinstance(self.nodes, tuple) or not isinstance(self.edges, tuple):
            raise ValueError("nodes and edges must be tuples")
        for item in self.nodes:
            item.validate()
        for item in self.edges:
            item.validate()
        ids = [x.node_id for x in self.nodes]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate node ID")
        node_ids = set(ids)
        for edge in self.edges:
            if edge.source_id not in node_ids or edge.target_id not in node_ids:
                raise ValueError("edge references unknown node")
        if len(set(self.edges)) != len(self.edges):
            raise ValueError("duplicate edge")
        for field, label in ((self.declared_assumptions, "assumption"),
                             (self.evidence_ids, "evidence ID"),
                             (self.verified_obligation_ids, "verified obligation ID")):
            if not isinstance(field, tuple) or len(field) != len(set(field)):
                raise ValueError(label + " values must be unique tuples")
            for value in field:
                _required(value, label)
        return self


@dataclass(frozen=True)
class GapObligation:
    obligation_id: str
    gap_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    gap_kind: str
    description: str
    required_action: str
    status: str = "OPEN"

    def validate(self):
        for name in ("obligation_id", "gap_id", "problem_id", "statement_id",
                     "description", "required_action"):
            _required(getattr(self, name), name)
        _sha(self.statement_sha256, "statement_sha256")
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        if self.gap_kind not in _GAP_KINDS:
            raise ValueError("unsupported gap kind")
        if self.status not in _OBLIGATION_STATES:
            raise ValueError("unsupported obligation status")
        return self


@dataclass(frozen=True)
class ResearchAction:
    action_id: str
    gap_id: str
    strategy: str
    expected_gap_impact: float
    evidence_value: float
    dependency_criticality: float
    uncertainty: float
    estimated_cost: float
    risk: float

    def validate(self):
        for name in ("action_id", "gap_id", "strategy"):
            _required(getattr(self, name), name)
        for name in ("expected_gap_impact", "evidence_value",
                     "dependency_criticality", "uncertainty", "risk"):
            _unit(getattr(self, name), name)
        if isinstance(self.estimated_cost, bool) or not isinstance(self.estimated_cost, (int, float)) or self.estimated_cost <= 0:
            raise ValueError("estimated_cost must be positive")
        return self


@dataclass(frozen=True)
class RankedResearchAction:
    action_id: str
    gap_id: str
    strategy: str
    priority_score: float
    rank: int


@dataclass(frozen=True)
class TopologicalGapReport:
    evaluation_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    current_state_sha256: str
    target_state_sha256: str
    missing_nodes: tuple[str, ...]
    missing_edges: tuple[tuple[str, str, str], ...]
    missing_assumptions: tuple[str, ...]
    unresolved_obligations: tuple[str, ...]
    missing_evidence_gaps: tuple[str, ...]
    gaps: tuple[GapObligation, ...]
    ranked_actions: tuple[RankedResearchAction, ...]
    structural_gap_count: int
    verified_gap_count: int
    structural_coverage: float
    evidence_coverage: float
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class GapReductionReport:
    baseline_report_sha256: str
    updated_report_sha256: str
    baseline_gap_count: int
    remaining_gap_count: int
    verified_gap_reduction: int
    newly_discovered_gap_count: int
    reduction_rate: float
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def _state_payload(state):
    return asdict(state)


def state_digest(state: MathematicalState) -> str:
    state.validate()
    return _digest(_state_payload(state))


def _gap_id(kind, key, statement_sha):
    return _digest({"kind": kind, "key": key, "statement_sha256": statement_sha})[:24]


def _priority(action: ResearchAction) -> float:
    # A transparent planning heuristic, not a probability of theorem success.
    benefit = (0.35 * action.expected_gap_impact
               + 0.25 * action.evidence_value
               + 0.25 * action.dependency_criticality
               + 0.15 * (1.0 - action.uncertainty))
    return benefit * (1.0 - action.risk) / action.estimated_cost


def evaluate_topological_gaps(evaluation_id: str, current: MathematicalState,
                              target: MathematicalState,
                              obligations: Iterable[GapObligation],
                              actions: Iterable[ResearchAction]) -> TopologicalGapReport:
    """Compare exact-bound current/target states and rank gap-closing actions."""
    _required(evaluation_id, "evaluation_id")
    current.validate()
    target.validate()
    if (current.problem_id, current.statement_id, current.statement_version,
        current.statement_sha256) != (target.problem_id, target.statement_id,
        target.statement_version, target.statement_sha256):
        raise ValueError("current and target theorem bindings must match")
    obligation_rows = tuple(obligations)
    action_rows = tuple(actions)
    for item in obligation_rows:
        item.validate()
    for item in action_rows:
        item.validate()
    by_gap = {x.gap_id: x for x in obligation_rows}
    if len(by_gap) != len(obligation_rows):
        raise ValueError("duplicate obligation gap binding")
    if len({x.obligation_id for x in obligation_rows}) != len(obligation_rows):
        raise ValueError("duplicate obligation ID")
    if any(x.problem_id != current.problem_id or
           (x.statement_id, x.statement_version, x.statement_sha256) !=
           (current.statement_id, current.statement_version, current.statement_sha256)
           for x in obligation_rows):
        raise ValueError("obligation theorem binding mismatch")

    current_nodes = {x.node_id: x for x in current.nodes}
    target_nodes = {x.node_id: x for x in target.nodes}
    missing_nodes = tuple(sorted(set(target_nodes) - set(current_nodes)))
    current_edges = {(x.source_id, x.target_id, x.relation) for x in current.edges}
    target_edges = {(x.source_id, x.target_id, x.relation) for x in target.edges}
    missing_edges = tuple(sorted(target_edges - current_edges))
    missing_assumptions = tuple(sorted(set(target.declared_assumptions) -
                                        set(current.declared_assumptions)))
    # Target nodes' assumptions are also required state elements.
    target_node_assumptions = {a for node in target.nodes for a in node.assumptions}
    current_node_assumptions = {a for node in current.nodes for a in node.assumptions}
    missing_assumptions = tuple(sorted(set(missing_assumptions) |
        (target_node_assumptions - current_node_assumptions)))

    raw = []
    for node_id in missing_nodes:
        raw.append(("MISSING_NODE", node_id, "Required mathematical node is absent",
                    "Formalize or derive the missing object"))
    for edge in missing_edges:
        key = "|".join(edge)
        raw.append(("MISSING_EDGE", key, "Required mathematical relationship is absent",
                    "Derive, establish, or refute the required relationship"))
    for assumption in missing_assumptions:
        raw.append(("MISSING_ASSUMPTION", assumption,
                    "Required assumption is not represented in the current state",
                    "State and justify the required assumption"))
    for item in obligation_rows:
        if item.status not in {"VERIFIED", "REJECTED"}:
            raw.append(("UNRESOLVED_OBLIGATION", item.gap_id,
                        item.description, item.required_action))
    # Evidence gaps are explicit target evidence identifiers not yet represented.
    missing_evidence = tuple(sorted(set(target.evidence_ids) - set(current.evidence_ids)))
    for evidence_id in missing_evidence:
        raw.append(("MISSING_EVIDENCE", evidence_id,
                    "Required evidence artifact is absent from the current state",
                    "Acquire, inspect, and validate the referenced evidence"))

    gaps = []
    for kind, key, description, action_text in raw:
        gid = _gap_id(kind, key, current.statement_sha256)
        existing = by_gap.get(gid)
        if existing is not None:
            gaps.append(existing)
        else:
            gaps.append(GapObligation(
                obligation_id="ob-" + gid, gap_id=gid,
                problem_id=current.problem_id, statement_id=current.statement_id,
                statement_version=current.statement_version,
                statement_sha256=current.statement_sha256, gap_kind=kind,
                description=description, required_action=action_text,
            ))
    gaps = tuple(sorted(gaps, key=lambda x: (x.gap_kind, x.gap_id)))
    gap_ids = {x.gap_id for x in gaps}
    if any(x.gap_id not in gap_ids for x in action_rows):
        raise ValueError("research action references a gap not present in this evaluation")
    if len({x.action_id for x in action_rows}) != len(action_rows):
        raise ValueError("duplicate action ID")

    ranked = []
    for action in action_rows:
        ranked.append((action, _priority(action)))
    ranked.sort(key=lambda pair: (-pair[1], pair[0].gap_id, pair[0].action_id))
    ranked_actions = tuple(RankedResearchAction(
        item.action_id, item.gap_id, item.strategy, score, index + 1)
        for index, (item, score) in enumerate(ranked))

    structural_gap_count = len(gaps)
    verified_ids = set(current.verified_obligation_ids)
    verified_gap_count = sum(1 for item in gaps
                             if item.status == "VERIFIED" or item.obligation_id in verified_ids)
    # Verified gap count cannot exceed the gaps represented by this report.
    structural_coverage = (1.0 if structural_gap_count == 0 else
                           max(0.0, min(1.0, verified_gap_count / structural_gap_count)))
    evidence_total = len(target.evidence_ids)
    evidence_present = len(set(target.evidence_ids) & set(current.evidence_ids))
    evidence_coverage = 1.0 if evidence_total == 0 else evidence_present / evidence_total
    decision = "GAPS_REMAIN_RESEARCH_REQUIRED" if gaps else "STRUCTURAL_TARGET_MATCH_REQUIRES_FORMAL_VERIFICATION"
    payload = {
        "evaluation_id": evaluation_id, "problem_id": current.problem_id,
        "statement_id": current.statement_id, "statement_version": current.statement_version,
        "current_state_sha256": state_digest(current), "target_state_sha256": state_digest(target),
        "missing_nodes": missing_nodes, "missing_edges": missing_edges,
        "missing_assumptions": missing_assumptions,
        "unresolved_obligations": tuple(sorted(x.obligation_id for x in gaps
                                                 if x.gap_kind == "UNRESOLVED_OBLIGATION")),
        "missing_evidence_gaps": missing_evidence,
        "gaps": [asdict(x) for x in gaps],
        "ranked_actions": [asdict(x) for x in ranked_actions],
        "structural_gap_count": structural_gap_count,
        "verified_gap_count": verified_gap_count,
        "structural_coverage": structural_coverage,
        "evidence_coverage": evidence_coverage, "decision": decision,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    report = TopologicalGapReport(
        evaluation_id, current.problem_id, current.statement_id,
        current.statement_version, payload["current_state_sha256"],
        payload["target_state_sha256"], missing_nodes, missing_edges,
        missing_assumptions, payload["unresolved_obligations"], missing_evidence,
        gaps, ranked_actions, structural_gap_count, verified_gap_count,
        structural_coverage, evidence_coverage, decision, _digest(payload))
    validate_topological_gap_report(report)
    return report


def assess_gap_reduction(baseline: TopologicalGapReport,
                         updated: TopologicalGapReport) -> GapReductionReport:
    """Compare gap identities; only explicit VERIFIED statuses count as closure."""
    validate_topological_gap_report(baseline)
    validate_topological_gap_report(updated)
    if (baseline.problem_id, baseline.statement_id, baseline.statement_version) != (
        updated.problem_id, updated.statement_id, updated.statement_version):
        raise ValueError("gap-reduction reports must reference the same theorem version")
    before = {x.gap_id: x for x in baseline.gaps}
    after = {x.gap_id: x for x in updated.gaps}
    removed = set(before) - set(after)
    verified_after = {x.gap_id for x in updated.gaps if x.status == "VERIFIED"}
    # A disappearing gap is not assumed verified; it is counted only when the
    # updated state carries a matching verified obligation identifier.
    verified_removed = {gid for gid in removed
                        if before[gid].obligation_id in
                        _verified_ids_from_report_context(updated)}
    verified_present = verified_after & set(before)
    reduction = len(verified_removed) + len(verified_present)
    newly_discovered = len(set(after) - set(before))
    denominator = len(before)
    rate = 1.0 if denominator == 0 and reduction == 0 else (
        reduction / denominator if denominator else 0.0)
    decision = ("VERIFIED_GAP_REDUCTION_RECORDED" if reduction > 0
                else "NO_VERIFIED_GAP_REDUCTION_ESTABLISHED")
    payload = {
        "baseline_report_sha256": baseline.report_sha256,
        "updated_report_sha256": updated.report_sha256,
        "baseline_gap_count": len(before), "remaining_gap_count": len(after),
        "verified_gap_reduction": reduction,
        "newly_discovered_gap_count": newly_discovered,
        "reduction_rate": rate, "decision": decision,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    report = GapReductionReport(
        baseline.report_sha256, updated.report_sha256, len(before), len(after),
        reduction, newly_discovered, rate, decision, _digest(payload))
    validate_gap_reduction_report(report)
    return report


def _verified_ids_from_report_context(report):
    # A report's explicit VERIFIED obligation rows are the only portable proof
    # of gap closure here. Removed gaps need a matching verified row in the
    # updated report; absent rows do not silently count as closure.
    return {x.obligation_id for x in report.gaps if x.status == "VERIFIED"}


def validate_topological_gap_report(report: TopologicalGapReport):
    if not isinstance(report, TopologicalGapReport):
        raise ValueError("TopologicalGapReport required")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("TGA report cannot promote theorem state")
    if report.structural_gap_count != len(report.gaps):
        raise ValueError("structural gap count mismatch")
    if not 0.0 <= report.structural_coverage <= 1.0 or not 0.0 <= report.evidence_coverage <= 1.0:
        raise ValueError("coverage values must be in [0, 1]")
    payload = {k: v for k, v in asdict(report).items() if k != "report_sha256"}
    if _digest(payload) != report.report_sha256:
        raise ValueError("topological gap report digest mismatch")


def validate_gap_reduction_report(report: GapReductionReport):
    if not isinstance(report, GapReductionReport):
        raise ValueError("GapReductionReport required")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("gap reduction cannot promote theorem state")
    if report.verified_gap_reduction < 0 or report.baseline_gap_count < 0 or report.remaining_gap_count < 0:
        raise ValueError("gap counts cannot be negative")
    if not 0.0 <= report.reduction_rate <= 1.0:
        raise ValueError("reduction rate must be in [0, 1]")
    payload = {k: v for k, v in asdict(report).items() if k != "report_sha256"}
    if _digest(payload) != report.report_sha256:
        raise ValueError("gap reduction digest mismatch")
