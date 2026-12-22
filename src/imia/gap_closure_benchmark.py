"""End-to-end evidence-bound gap-closure benchmark.

This benchmark compares baseline and updated TGA reports, requires exact
ledger-backed evidence for every claimed closure, and treats a closure as
verified only when the updated TGA obligation is explicitly VERIFIED and a
matching ledger record is present. It never establishes theorem truth.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from typing import Iterable

from .topological_gap_solution_engine import (
    TopologicalGapReport, validate_topological_gap_report,
)
from .verification_evidence_ledger import VerificationEvidenceLedger

def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False, default=str).encode("utf-8")
def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()
def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")

@dataclass(frozen=True)
class GapClosureAssessment:
    gap_id: str
    obligation_id: str
    disposition: str
    evidence_id: str
    evidence_record_sha256: str
    blockers: tuple[str, ...]

@dataclass(frozen=True)
class GapClosureBenchmarkReport:
    benchmark_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    baseline_report_sha256: str
    updated_report_sha256: str
    ledger_before_tip: str
    ledger_after_tip: str
    baseline_gap_count: int
    updated_gap_count: int
    verified_closure_count: int
    unsupported_disappearance_count: int
    newly_discovered_gap_count: int
    unresolved_gap_count: int
    assessments: tuple[GapClosureAssessment, ...]
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False

def _tip(ledger):
    return ledger.records[-1].record_sha256 if ledger.records else "0" * 64

def evaluate_gap_closure_benchmark(
    benchmark_id: str,
    baseline: TopologicalGapReport,
    updated: TopologicalGapReport,
    ledger_before: VerificationEvidenceLedger,
    ledger_after: VerificationEvidenceLedger,
) -> GapClosureBenchmarkReport:
    _required(benchmark_id, "benchmark_id")
    validate_topological_gap_report(baseline)
    validate_topological_gap_report(updated)
    ledger_before.validate()
    ledger_after.validate()
    binding = (baseline.problem_id, baseline.statement_id, baseline.statement_version)
    if binding != (updated.problem_id, updated.statement_id, updated.statement_version):
        raise ValueError("baseline and updated reports must bind the same theorem version")
    if any((r.problem_id, r.statement_id, r.statement_version) != binding
           for r in ledger_after.records):
        raise ValueError("ledger contains a different theorem binding")
    if ledger_after.records[:len(ledger_before.records)] != ledger_before.records:
        raise ValueError("updated ledger must preserve the exact baseline ledger prefix")
    before = {x.gap_id: x for x in baseline.gaps}
    after = {x.gap_id: x for x in updated.gaps}
    records = {x.evidence_id: x for x in ledger_after.records}
    assessments = []
    verified = unsupported = 0
    for gap_id, old in sorted(before.items()):
        new = after.get(gap_id)
        if new is None:
            # A gap disappearing from a graph is not enough. Require a matching
            # VERIFIED obligation row retained in the updated report.
            verified_rows = [x for x in updated.gaps
                             if x.obligation_id == old.obligation_id and x.status == "VERIFIED"]
            matching = [r for r in ledger_after.records
                        if r.gap_id == old.gap_id and r.obligation_id == old.obligation_id
                        and r.outcome == "VERIFIED"]
            if verified_rows and matching:
                rec = matching[-1]
                verified += 1
                assessments.append(GapClosureAssessment(
                    old.gap_id, old.obligation_id, "VERIFIED_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_PROOF_REVIEW",
                    rec.evidence_id, rec.record_sha256, ()))
            else:
                unsupported += 1
                assessments.append(GapClosureAssessment(
                    old.gap_id, old.obligation_id, "DISAPPEARANCE_NOT_VERIFIED", "", "",
                    ("NO_RETAINED_VERIFIED_OBLIGATION_AND_MATCHING_LEDGER_RECORD",)))
        elif new.status == "VERIFIED":
            matching = [r for r in ledger_after.records
                        if r.gap_id == old.gap_id and r.obligation_id == old.obligation_id
                        and r.outcome == "VERIFIED"]
            if matching:
                rec = matching[-1]
                verified += 1
                disposition = "VERIFIED_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_PROOF_REVIEW"
                blockers = ()
                evidence_id, evidence_sha = rec.evidence_id, rec.record_sha256
            else:
                disposition = "VERIFIED_STATUS_WITHOUT_MATCHING_LEDGER_EVIDENCE"
                blockers = ("MISSING_EXACT_GAP_OBLIGATION_LEDGER_RECORD",)
                evidence_id, evidence_sha = "", ""
                unsupported += 1
            assessments.append(GapClosureAssessment(old.gap_id, old.obligation_id,
                disposition, evidence_id, evidence_sha, blockers))
        else:
            assessments.append(GapClosureAssessment(
                old.gap_id, old.obligation_id, "STILL_OPEN_OR_NOT_VERIFIED", "", "",
                ("OBLIGATION_NOT_EXPLICITLY_VERIFIED",)))
    new_ids = set(after) - set(before)
    unresolved = sum(x.status != "VERIFIED" for x in updated.gaps)
    if unsupported:
        decision = "GAP_CLOSURE_BENCHMARK_BLOCKED_UNSUPPORTED_DISAPPEARANCE"
    elif verified:
        decision = "VERIFIED_GAP_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_PROOF_REVIEW"
    else:
        decision = "NO_VERIFIED_GAP_CLOSURE_ESTABLISHED"
    payload = {
        "benchmark_id": benchmark_id, "problem_id": baseline.problem_id,
        "statement_id": baseline.statement_id, "statement_version": baseline.statement_version,
        "baseline_report_sha256": baseline.report_sha256,
        "updated_report_sha256": updated.report_sha256,
        "ledger_before_tip": _tip(ledger_before), "ledger_after_tip": _tip(ledger_after),
        "baseline_gap_count": len(before), "updated_gap_count": len(after),
        "verified_closure_count": verified, "unsupported_disappearance_count": unsupported,
        "newly_discovered_gap_count": len(new_ids), "unresolved_gap_count": unresolved,
        "assessments": [asdict(x) for x in assessments], "decision": decision,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    return GapClosureBenchmarkReport(
        benchmark_id, baseline.problem_id, baseline.statement_id, baseline.statement_version,
        baseline.report_sha256, updated.report_sha256, _tip(ledger_before), _tip(ledger_after),
        len(before), len(after), verified, unsupported, len(new_ids), unresolved,
        tuple(assessments), decision, _digest(payload))

def validate_gap_closure_benchmark_report(report: GapClosureBenchmarkReport):
    if not isinstance(report, GapClosureBenchmarkReport):
        raise ValueError("GapClosureBenchmarkReport required")
    if report.verified_closure_count != sum(
        x.disposition == "VERIFIED_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_PROOF_REVIEW"
        for x in report.assessments
    ):
        raise ValueError("verified closure count mismatch")
    if report.unsupported_disappearance_count != sum(
        bool(x.blockers) and x.disposition in {
            "DISAPPEARANCE_NOT_VERIFIED", "VERIFIED_STATUS_WITHOUT_MATCHING_LEDGER_EVIDENCE"
        } for x in report.assessments
    ):
        raise ValueError("unsupported closure count mismatch")
    if report.baseline_gap_count != len(report.assessments):
        raise ValueError("baseline gap assessment count mismatch")
    if report.unresolved_gap_count < 0 or report.newly_discovered_gap_count < 0:
        raise ValueError("invalid gap counts")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False
    ):
        raise ValueError("benchmark cannot promote theorem state")
    payload = {k: v for k, v in asdict(report).items() if k != "report_sha256"}
    if _digest(payload) != report.report_sha256:
        raise ValueError("benchmark report digest mismatch")
    return True
