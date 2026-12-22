"""Six-problem gap coverage and research prioritization.

Aggregates declared TGA snapshots, research-track states, resource estimates,
and ledger-bound evidence across the six OPEN Millennium campaigns. Scores are
transparent planning heuristics, never theorem-success probabilities.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import re
from typing import Iterable

from .millennium_adapters import get_problem_adapter, list_problem_adapters, OPEN
from .topological_gap_solution_engine import TopologicalGapReport
from .verification_evidence_ledger import VerificationEvidenceLedger

OPEN_PROBLEM_IDS = tuple(x.problem_id for x in list_problem_adapters(include_solved=False))
TRACK_STATES = frozenset({"COMPLETE", "PARTIAL", "BLOCKED", "INCONCLUSIVE", "NOT_STARTED"})
_SHA = re.compile(r"^[0-9a-f]{64}$")


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False, default=str).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value, name):
    if not isinstance(value, str) or _SHA.fullmatch(value) is None:
        raise ValueError(name + " must be lowercase SHA-256")


def _finite_nonnegative(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(name + " must be finite and non-negative")


@dataclass(frozen=True)
class ProblemCoverageInput:
    problem_id: str
    gap_report: TopologicalGapReport
    evidence_ledger: VerificationEvidenceLedger
    track_states: tuple[tuple[str, str], ...]
    estimated_resource_units: float
    blockers: tuple[str, ...] = ()

    def validate(self):
        adapter = get_problem_adapter(self.problem_id)
        if adapter.status != OPEN:
            raise ValueError("only open Millennium problems can enter prioritization")
        report = self.gap_report
        if not isinstance(report, TopologicalGapReport):
            raise ValueError("TopologicalGapReport required")
        _required(report.evaluation_id, "gap_report.evaluation_id")
        if report.problem_id != self.problem_id:
            raise ValueError("gap report problem binding mismatch")
        _required(report.statement_id, "gap_report.statement_id")
        if isinstance(report.statement_version, bool) or not isinstance(report.statement_version, int) or report.statement_version < 1:
            raise ValueError("gap report statement version must be positive")
        _sha(report.current_state_sha256, "current_state_sha256")
        _sha(report.target_state_sha256, "target_state_sha256")
        _sha(report.report_sha256, "gap_report_sha256")
        if report.structural_gap_count != len(report.gaps):
            raise ValueError("structural gap count does not match gap records")
        if not 0.0 <= report.structural_coverage <= 1.0 or not 0.0 <= report.evidence_coverage <= 1.0:
            raise ValueError("gap coverage ratios must be in [0, 1]")
        self.evidence_ledger.validate()
        for record in self.evidence_ledger.records:
            if (record.problem_id, record.statement_id, record.statement_version) != (
                self.problem_id, report.statement_id, report.statement_version
            ):
                raise ValueError("ledger contains evidence for a different theorem version")
        expected_tracks = set(adapter.research_tracks)
        states = dict(self.track_states)
        if len(states) != len(self.track_states) or set(states) != expected_tracks:
            raise ValueError("track_states must contain every canonical research track exactly once")
        if any(state not in TRACK_STATES for state in states.values()):
            raise ValueError("unsupported research track state")
        _finite_nonnegative(self.estimated_resource_units, "estimated_resource_units")
        if any(not isinstance(x, str) or not x.strip() for x in self.blockers):
            raise ValueError("blockers must be non-empty strings")
        return self


@dataclass(frozen=True)
class ProblemCoverageAssessment:
    problem_id: str
    problem_title: str
    statement_id: str
    statement_version: int
    gap_report_sha256: str
    structural_gap_count: int
    unresolved_gap_count: int
    declared_verified_gap_count: int
    structural_coverage: float
    evidence_coverage: float
    research_track_coverage: float
    completed_track_count: int
    total_track_count: int
    ledger_record_count: int
    ledger_evidence_gap_match_count: int
    stale_or_unmatched_evidence_count: int
    estimated_resource_units: float
    blockers: tuple[str, ...]
    priority_score: float
    priority_rank: int
    assessment_sha256: str


@dataclass(frozen=True)
class SixProblemPrioritizationReport:
    prioritization_id: str
    expected_problem_ids: tuple[str, ...]
    covered_problem_ids: tuple[str, ...]
    missing_problem_ids: tuple[str, ...]
    assessments: tuple[ProblemCoverageAssessment, ...]
    selected_problem_ids: tuple[str, ...]
    unselected_problem_ids: tuple[str, ...]
    resource_budget: float
    allocated_resource_units: float
    total_structural_gaps: int
    total_unresolved_gaps: int
    aggregate_structural_coverage: float
    aggregate_evidence_coverage: float
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def _problem_score(unresolved, gap_count, track_coverage, evidence_coverage,
                   blockers, cost):
    # Deliberately interpretable prioritization heuristic, not probability of solving.
    gap_pressure = 0.0 if gap_count == 0 else unresolved / gap_count
    evidence_deficit = 1.0 - evidence_coverage
    track_deficit = 1.0 - track_coverage
    blocker_pressure = min(len(blockers), 5) / 5.0
    benefit = (0.40 * gap_pressure + 0.25 * evidence_deficit
               + 0.20 * track_deficit + 0.15 * blocker_pressure)
    return round(benefit / max(cost, 1.0), 8)


def evaluate_six_problem_prioritization(
    prioritization_id: str,
    inputs: Iterable[ProblemCoverageInput],
    resource_budget: float,
) -> SixProblemPrioritizationReport:
    _required(prioritization_id, "prioritization_id")
    _finite_nonnegative(resource_budget, "resource_budget")
    rows = tuple(inputs)
    by_id = {}
    for row in rows:
        row.validate()
        if row.problem_id in by_id:
            raise ValueError("duplicate problem coverage input")
        by_id[row.problem_id] = row
    unknown = set(by_id) - set(OPEN_PROBLEM_IDS)
    if unknown:
        raise ValueError("unknown or non-open problem in portfolio")
    covered = tuple(x for x in OPEN_PROBLEM_IDS if x in by_id)
    missing = tuple(x for x in OPEN_PROBLEM_IDS if x not in by_id)
    provisional = []
    for problem_id in covered:
        item = by_id[problem_id]
        adapter = get_problem_adapter(problem_id)
        gap = item.gap_report
        tracks = dict(item.track_states)
        track_coverage = sum(v == "COMPLETE" for v in tracks.values()) / len(tracks)
        gap_pairs = {(x.gap_id, x.obligation_id) for x in gap.gaps}
        matched = [x for x in item.evidence_ledger.records
                   if (x.gap_id, x.obligation_id) in gap_pairs]
        stale_or_unmatched = len(item.evidence_ledger.records) - len(matched)
        # Count distinct obligations with a VERIFIED label for reporting only.
        # Such a label never closes a gap in this prioritization module.
        declared_verified_obligations = {
            (x.gap_id, x.obligation_id) for x in matched if x.outcome == "VERIFIED"
        }
        declared_verified = len(declared_verified_obligations)
        unresolved = gap.structural_gap_count
        blockers = tuple(sorted(set(item.blockers) |
                         ({"NO_RESEARCH_TRACK_COMPLETE"} if track_coverage == 0 else set()) |
                         ({"UNRESOLVED_STRUCTURAL_GAPS"} if unresolved else set()) |
                         ({"UNMATCHED_OR_UNSCOPED_LEDGER_EVIDENCE"} if stale_or_unmatched else set())))
        score = _problem_score(unresolved, gap.structural_gap_count,
                               track_coverage, gap.evidence_coverage,
                               blockers, item.estimated_resource_units)
        provisional.append({
            "problem_id": problem_id, "problem_title": adapter.title,
            "statement_id": gap.statement_id, "statement_version": gap.statement_version,
            "gap_report_sha256": gap.report_sha256,
            "structural_gap_count": gap.structural_gap_count,
            "unresolved_gap_count": unresolved,
            "declared_verified_gap_count": declared_verified,
            "structural_coverage": gap.structural_coverage,
            "evidence_coverage": gap.evidence_coverage,
            "research_track_coverage": round(track_coverage, 6),
            "completed_track_count": sum(v == "COMPLETE" for v in tracks.values()),
            "total_track_count": len(tracks),
            "ledger_record_count": len(item.evidence_ledger.records),
            "ledger_evidence_gap_match_count": len(matched),
            "stale_or_unmatched_evidence_count": stale_or_unmatched,
            "estimated_resource_units": float(item.estimated_resource_units),
            "blockers": blockers, "priority_score": score,
        })
    # Deterministic tie-breaking by canonical problem ID.
    provisional.sort(key=lambda x: (-x["priority_score"], x["problem_id"]))
    assessments = []
    for rank, payload in enumerate(provisional, 1):
        assessments.append(ProblemCoverageAssessment(
            **payload, priority_rank=rank, assessment_sha256=_digest(payload | {"priority_rank": rank})
        ))
    selected = []
    allocated = 0.0
    for assessment in assessments:
        cost = assessment.estimated_resource_units
        if allocated + cost <= resource_budget:
            selected.append(assessment.problem_id)
            allocated += cost
    unselected = tuple(x.problem_id for x in assessments if x.problem_id not in set(selected))
    total_gaps = sum(x.structural_gap_count for x in assessments)
    total_unresolved = sum(x.unresolved_gap_count for x in assessments)
    structural = 0.0 if total_gaps == 0 else round((total_gaps - total_unresolved) / total_gaps, 6)
    evidence_den = len(assessments)
    evidence = 0.0 if evidence_den == 0 else round(
        sum(x.evidence_coverage for x in assessments) / evidence_den, 6)
    if missing:
        decision = "INCOMPLETE_SIX_PROBLEM_COVERAGE"
    elif not selected and assessments:
        decision = "NO_PROBLEM_FITS_RESOURCE_BUDGET"
    else:
        decision = "SIX_PROBLEM_PRIORITIZATION_READY_FOR_RESEARCH_PLANNING"
    payload = {
        "prioritization_id": prioritization_id,
        "expected_problem_ids": OPEN_PROBLEM_IDS,
        "covered_problem_ids": covered, "missing_problem_ids": missing,
        "assessments": [asdict(x) for x in assessments],
        "selected_problem_ids": tuple(selected), "unselected_problem_ids": unselected,
        "resource_budget": float(resource_budget),
        "allocated_resource_units": round(allocated, 8),
        "total_structural_gaps": total_gaps, "total_unresolved_gaps": total_unresolved,
        "aggregate_structural_coverage": structural,
        "aggregate_evidence_coverage": evidence, "decision": decision,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    return SixProblemPrioritizationReport(
        prioritization_id, OPEN_PROBLEM_IDS, covered, missing, tuple(assessments),
        tuple(selected), unselected, float(resource_budget), round(allocated, 8),
        total_gaps, total_unresolved, structural, evidence, decision, _digest(payload)
    )


def validate_six_problem_prioritization_report(report: SixProblemPrioritizationReport):
    if not isinstance(report, SixProblemPrioritizationReport):
        raise ValueError("SixProblemPrioritizationReport required")
    if report.expected_problem_ids != OPEN_PROBLEM_IDS:
        raise ValueError("canonical six-problem set mismatch")
    if len({x.problem_id for x in report.assessments}) != len(report.assessments):
        raise ValueError("duplicate problem assessment")
    covered = tuple(x for x in OPEN_PROBLEM_IDS if x in {a.problem_id for a in report.assessments})
    missing = tuple(x for x in OPEN_PROBLEM_IDS if x not in set(covered))
    if report.covered_problem_ids != covered or report.missing_problem_ids != missing:
        raise ValueError("problem coverage mismatch")
    for assessment in report.assessments:
        if assessment.priority_rank < 1:
            raise ValueError("invalid priority rank")
        p = {k: v for k, v in asdict(assessment).items()
             if k not in {"priority_rank", "assessment_sha256"}}
        if _digest(p | {"priority_rank": assessment.priority_rank}) != assessment.assessment_sha256:
            raise ValueError("problem assessment digest mismatch")
    if report.allocated_resource_units > report.resource_budget:
        raise ValueError("resource budget exceeded")
    p = {k: v for k, v in asdict(report).items() if k != "report_sha256"}
    if _digest(p) != report.report_sha256:
        raise ValueError("portfolio report digest mismatch")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False
    ):
        raise ValueError("prioritization cannot promote theorem state")
    return True
