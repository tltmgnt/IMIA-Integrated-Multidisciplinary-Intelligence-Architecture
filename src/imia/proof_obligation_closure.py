"""Exact-bound proof-obligation closure assessment over Lean search evidence.

This is a read-only evidence-coverage and dependency assessment. A successful
Lean check is not independently accepted proof discharge.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from collections import deque
from typing import Any, Iterable

from .lean_tactic_search import LeanTacticSearchReport, validate_lean_tactic_search_report

SCHEMA = "imia.proof-obligation-closure.v1"
_SHA = re.compile(r"^[0-9a-f]{64}$")

def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False, default=str).encode("utf-8")
def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()
def _required(value: Any, name: str) -> None:
    if not isinstance(value, str) or not value.strip(): raise ValueError(name + " is required")
def _sha(value: Any, name: str) -> None:
    if not isinstance(value, str) or not _SHA.fullmatch(value): raise ValueError(name + " must be lowercase SHA-256")

@dataclass(frozen=True)
class ObligationSpec:
    obligation_id: str
    claim_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    depends_on: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()

    def validate(self):
        for name in ("obligation_id", "claim_id", "problem_id", "statement_id"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        _sha(self.statement_sha256, "statement_sha256")
        _sha(self.source_sha256, "source_sha256")
        if len(set(self.depends_on)) != len(self.depends_on):
            raise ValueError("duplicate dependency")
        for dep in self.depends_on: _required(dep, "dependency ID")
        if len(set(self.assumptions)) != len(self.assumptions):
            raise ValueError("duplicate assumption")
        for assumption in self.assumptions: _required(assumption, "assumption")
        return self

@dataclass(frozen=True)
class ObligationEvidence:
    obligation_id: str
    search_id: str
    search_report_sha256: str
    execution_status: str
    evidence_state: str
    blockers: tuple[str, ...]

@dataclass(frozen=True)
class ProofObligationClosureReport:
    claim_id: str
    root_obligations: tuple[str, ...]
    reachable_obligations: tuple[str, ...]
    evidence: tuple[ObligationEvidence, ...]
    missing_obligations: tuple[str, ...]
    unresolved_obligations: tuple[str, ...]
    blocked_dependencies: tuple[tuple[str, str], ...]
    declared_assumptions: tuple[str, ...]
    cycles: tuple[tuple[str, ...], ...]
    evidence_coverage: float
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_ASSESSED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False

def _closure(by_id: dict[str, ObligationSpec], roots: tuple[str, ...]):
    reachable, pending = set(), list(roots)
    while pending:
        current = pending.pop()
        if current in reachable: continue
        reachable.add(current)
        pending.extend(by_id[current].depends_on)
    return tuple(sorted(reachable))

def _cycles(by_id: dict[str, ObligationSpec]):
    colour, found = {}, []
    for start in sorted(by_id):
        if colour.get(start, 0): continue
        stack, path, positions = [(start, 0)], [], {}
        while stack:
            node, index = stack[-1]
            if colour.get(node, 0) == 0:
                colour[node] = 1
                positions[node] = len(path)
                path.append(node)
            deps = sorted(by_id[node].depends_on)
            if index < len(deps):
                child = deps[index]
                stack[-1] = (node, index + 1)
                state = colour.get(child, 0)
                if state == 0:
                    stack.append((child, 0))
                elif state == 1:
                    found.append(tuple(path[positions[child]:] + [child]))
            else:
                stack.pop()
                colour[node] = 2
                positions.pop(node, None)
                if path and path[-1] == node: path.pop()
    return tuple(sorted(set(found)))

def assess_proof_obligation_closure(claim_id: str, obligations: Iterable[ObligationSpec],
    search_reports: Iterable[LeanTacticSearchReport]) -> ProofObligationClosureReport:
    """Require one exact-bound Lean search report for each reachable obligation."""
    _required(claim_id, "claim_id")
    rows = tuple(obligations)
    if not rows: raise ValueError("obligations must be nonempty")
    for item in rows: item.validate()
    by_id = {x.obligation_id: x for x in rows}
    if len(by_id) != len(rows): raise ValueError("duplicate obligation ID")
    roots = tuple(sorted(x.obligation_id for x in rows if x.claim_id == claim_id))
    if not roots: raise ValueError("claim has no mapped root obligation")
    for item in rows:
        for dep in item.depends_on:
            if dep not in by_id: raise ValueError(f"unknown dependency {dep!r} from {item.obligation_id!r}")
            if by_id[dep].problem_id != item.problem_id:
                raise ValueError("cross-problem dependency requires an explicit reviewed transfer")
    cycles = _cycles(by_id)
    if cycles: raise ValueError("dependency cycle: " + repr(cycles))
    reachable = _closure(by_id, roots)
    reports = tuple(search_reports)
    report_by_id = {}
    for report in reports:
        validate_lean_tactic_search_report(report)
        if report.search_id in report_by_id: raise ValueError("duplicate search report ID")
        report_by_id[report.search_id] = report
    # A search report may only be assigned to one obligation, and assignment
    # is explicit through the search_id -> obligation_id map supplied below.
    raise_if_extra = set(report_by_id)
    return _build_report(claim_id, roots, reachable, by_id, report_by_id)

def _build_report(claim_id, roots, reachable, by_id, reports):
    # Reports are keyed by obligation ID by the public wrapper's normalized mapping.
    evidence, missing, unresolved, blocked = [], [], [], []
    declared_assumptions = sorted({a for oid in reachable for a in by_id[oid].assumptions})
    for oid in reachable:
        spec = by_id[oid]
        report = reports.get(oid)
        blockers = []
        if report is None:
            missing.append(oid)
            blockers.append("MISSING_LEAN_SEARCH_REPORT")
            status, search_id, report_sha = "NOT_RECORDED", "", ""
        else:
            if (report.problem_id, report.statement_id, report.statement_version,
                report.statement_sha256) != (spec.problem_id, spec.statement_id,
                spec.statement_version, spec.statement_sha256):
                blockers.append("STATEMENT_BINDING_MISMATCH")
            accepted = report.accepted_count == 1 and any(
                x.status == "LEAN_ACCEPTED" for x in report.attempts)
            if not accepted: blockers.append("NO_LEAN_ACCEPTED_CANDIDATE")
            status = "LEAN_ACCEPTED_REQUIRES_PROOF_REVIEW" if accepted and not blockers else "BLOCKED"
            search_id, report_sha = report.search_id, report.report_sha256
        for dep in spec.depends_on:
            if dep in reachable and (dep in missing or any(x.obligation_id == dep and x.evidence_state != "LEAN_ACCEPTED_REQUIRES_PROOF_REVIEW" for x in evidence)):
                blocked.append((oid, dep))
                blockers.append("DEPENDENCY_NOT_READY:" + dep)
        state = status if not blockers else "BLOCKED"
        if state != "LEAN_ACCEPTED_REQUIRES_PROOF_REVIEW": unresolved.append(oid)
        evidence.append(ObligationEvidence(oid, search_id, report_sha, status, state, tuple(sorted(set(blockers)))))
    coverage = (len(reachable) - len(missing)) / len(reachable) if reachable else 0.0
    if missing or unresolved or blocked:
        decision = "PROOF_OBLIGATION_CLOSURE_BLOCKED"
    else:
        decision = "ALL_REACHABLE_OBLIGATIONS_HAVE_LEAN_EVIDENCE_REQUIRES_PROOF_REVIEW"
    payload = {
        "claim_id": claim_id, "root_obligations": roots, "reachable_obligations": reachable,
        "evidence": [asdict(x) for x in evidence], "missing_obligations": tuple(missing),
        "unresolved_obligations": tuple(unresolved), "blocked_dependencies": tuple(blocked),
        "declared_assumptions": tuple(declared_assumptions), "cycles": (),
        "evidence_coverage": coverage, "decision": decision,
        "proof_validity": "NOT_ASSESSED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    return ProofObligationClosureReport(claim_id, roots, reachable, tuple(evidence),
        tuple(missing), tuple(unresolved), tuple(blocked), tuple(declared_assumptions),
        (), coverage, decision, _digest(payload))

def assess_obligation_closure(claim_id: str, obligations: Iterable[ObligationSpec],
    search_reports: Iterable[LeanTacticSearchReport],
    assignments: dict[str, str]) -> ProofObligationClosureReport:
    """Map obligation IDs to unique search IDs, then assess exact dependency closure."""
    rows = tuple(obligations)
    reports = tuple(search_reports)
    if not isinstance(assignments, dict): raise ValueError("assignments must map obligation IDs to search IDs")
    by_search = {}
    for report in reports:
        validate_lean_tactic_search_report(report)
        if report.search_id in by_search: raise ValueError("duplicate search report ID")
        by_search[report.search_id] = report
    if len(set(assignments.values())) != len(assignments):
        raise ValueError("a search report cannot be reused across obligations")
    if set(assignments.values()) != set(by_search):
        raise ValueError("every supplied search report must be assigned exactly once")
    by_id = {x.obligation_id: x for x in rows}
    if set(assignments) - set(by_id): raise ValueError("assignment references unknown obligation")
    normalized = {}
    for oid, sid in assignments.items():
        normalized[oid] = by_search[sid]
    # Reuse the strict graph and exact-binding checks in the core assessor.
    _required(claim_id, "claim_id")
    if not rows: raise ValueError("obligations must be nonempty")
    for item in rows: item.validate()
    if len(by_id) != len(rows): raise ValueError("duplicate obligation ID")
    roots = tuple(sorted(x.obligation_id for x in rows if x.claim_id == claim_id))
    if not roots: raise ValueError("claim has no mapped root obligation")
    for item in rows:
        for dep in item.depends_on:
            if dep not in by_id: raise ValueError(f"unknown dependency {dep!r}")
            if by_id[dep].problem_id != item.problem_id:
                raise ValueError("cross-problem dependency requires an explicit reviewed transfer")
    if _cycles(by_id): raise ValueError("dependency cycle detected")
    reachable = _closure(by_id, roots)
    extra = set(normalized) - set(reachable)
    if extra: raise ValueError("search reports assigned to unreachable obligations: " + repr(sorted(extra)))
    report = _build_report(claim_id, roots, reachable, by_id, normalized)
    validate_obligation_closure_report(report)
    return report

def validate_obligation_closure_report(report: ProofObligationClosureReport) -> None:
    if not isinstance(report, ProofObligationClosureReport): raise ValueError("ProofObligationClosureReport required")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != ("NOT_ASSESSED", "NOT_ASSESSED", False):
        raise ValueError("obligation evidence cannot promote proof or theorem state")
    if report.evidence_coverage < 0 or report.evidence_coverage > 1:
        raise ValueError("invalid evidence coverage")
    if set(report.unresolved_obligations) - set(report.reachable_obligations):
        raise ValueError("unresolved obligation outside reachable closure")
    payload = {k: v for k, v in asdict(report).items() if k != "report_sha256"}
    if _digest(payload) != report.report_sha256: raise ValueError("closure report digest mismatch")
