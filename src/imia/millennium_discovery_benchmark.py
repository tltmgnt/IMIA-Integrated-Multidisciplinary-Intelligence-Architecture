"""Comparable, evidence-aware benchmarks across the six open Millennium Problems.

The benchmark aggregates caller-supplied measurements; it does not run research,
validate evidence artifacts, or infer theorem truth from performance metrics.
"""
from dataclasses import asdict, dataclass
import hashlib, json, math, re
from typing import Iterable
from .millennium_adapters import OPEN, get_problem_adapter, list_problem_adapters

OPEN_PROBLEM_IDS = tuple(x.problem_id for x in list_problem_adapters(include_solved=False))
TRACK_STATES = frozenset({"COMPLETE", "PARTIAL", "BLOCKED", "INCONCLUSIVE", "NOT_STARTED"})

def _canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")
def _digest(x): return hashlib.sha256(_canonical(x)).hexdigest()
def _required(x, name):
    if not isinstance(x, str) or not x.strip(): raise ValueError(name + " is required")
def _sha(x, name):
    if not isinstance(x, str) or re.fullmatch(r"[0-9a-f]{64}", x) is None:
        raise ValueError(name + " must be lowercase SHA-256")
def _count(x, name):
    if isinstance(x, bool) or not isinstance(x, int) or x < 0:
        raise ValueError(name + " must be a non-negative integer")
def _ratio(n, d): return 0.0 if d == 0 else round(n / d, 6)

@dataclass(frozen=True)
class ProblemBenchmarkInput:
    campaign_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    completed_tracks: tuple[str, ...]
    track_states: tuple[tuple[str, str], ...]
    candidate_count: int
    obligation_count: int
    covered_obligation_count: int
    evidence_count: int
    supporting_evidence_count: int
    contradicting_evidence_count: int
    inconclusive_evidence_count: int
    reproduced_candidate_count: int
    independently_reviewed_candidate_count: int
    lean_accepted_count: int
    lean_rejected_count: int
    lean_inconclusive_count: int
    resource_units: float
    elapsed_seconds: float
    blockers: tuple[str, ...]
    evidence_manifest_sha256: str

    def validate(self):
        for n in ("campaign_id", "problem_id", "statement_id"): _required(getattr(self, n), n)
        adapter = get_problem_adapter(self.problem_id)
        if adapter.status != OPEN: raise ValueError("benchmark accepts only open Millennium problems")
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        for n in ("statement_sha256", "source_sha256", "evidence_manifest_sha256"):
            _sha(getattr(self, n), n)
        for n in ("candidate_count", "obligation_count", "covered_obligation_count",
                  "evidence_count", "supporting_evidence_count", "contradicting_evidence_count",
                  "inconclusive_evidence_count", "reproduced_candidate_count",
                  "independently_reviewed_candidate_count", "lean_accepted_count",
                  "lean_rejected_count", "lean_inconclusive_count"):
            _count(getattr(self, n), n)
        if self.covered_obligation_count > self.obligation_count: raise ValueError("covered obligations exceed total")
        if self.supporting_evidence_count + self.contradicting_evidence_count + self.inconclusive_evidence_count > self.evidence_count:
            raise ValueError("classified evidence exceeds evidence count")
        for n in ("reproduced_candidate_count", "independently_reviewed_candidate_count",
                  "lean_accepted_count", "lean_rejected_count", "lean_inconclusive_count"):
            if getattr(self, n) > self.candidate_count: raise ValueError(n + " exceeds candidate count")
        if not isinstance(self.resource_units, (int, float)) or isinstance(self.resource_units, bool) or not math.isfinite(self.resource_units) or self.resource_units < 0:
            raise ValueError("resource_units must be finite and non-negative")
        if not isinstance(self.elapsed_seconds, (int, float)) or isinstance(self.elapsed_seconds, bool) or not math.isfinite(self.elapsed_seconds) or self.elapsed_seconds < 0:
            raise ValueError("elapsed_seconds must be finite and non-negative")
        expected = set(adapter.research_tracks)
        states = dict(self.track_states)
        if len(states) != len(self.track_states) or set(states) != expected:
            raise ValueError("track_states must cover each canonical research track exactly once")
        if any(v not in TRACK_STATES for v in states.values()): raise ValueError("unsupported track state")
        if set(self.completed_tracks) != {k for k, v in states.items() if v == "COMPLETE"}:
            raise ValueError("completed_tracks must match COMPLETE track states")
        if len(self.completed_tracks) != len(set(self.completed_tracks)): raise ValueError("duplicate completed track")
        if any(not isinstance(x, str) or not x.strip() for x in self.blockers): raise ValueError("blockers must be non-empty strings")
        return self

@dataclass(frozen=True)
class ProblemBenchmarkResult:
    problem_id: str
    problem_title: str
    campaign_id: str
    research_track_coverage: float
    candidate_count: int
    proof_obligation_coverage: float
    evidence_support_rate: float
    contradiction_rate: float
    inconclusive_evidence_rate: float
    reproducibility_rate: float
    independent_review_rate: float
    lean_acceptance_rate: float
    lean_rejection_rate: float
    lean_inconclusive_rate: float
    resource_units: float
    elapsed_seconds: float
    candidates_per_resource_unit: float
    blockers: tuple[str, ...]
    evidence_manifest_sha256: str
    result_sha256: str

@dataclass(frozen=True)
class MillenniumBenchmarkReport:
    benchmark_id: str
    results: tuple[ProblemBenchmarkResult, ...]
    expected_problem_ids: tuple[str, ...]
    covered_problem_ids: tuple[str, ...]
    missing_problem_ids: tuple[str, ...]
    aggregate_candidate_count: int
    aggregate_obligation_coverage: float
    aggregate_reproducibility_rate: float
    aggregate_independent_review_rate: float
    aggregate_lean_acceptance_rate: float
    total_resource_units: float
    total_elapsed_seconds: float
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False

def evaluate_problem_benchmark(item: ProblemBenchmarkInput) -> ProblemBenchmarkResult:
    item.validate()
    adapter = get_problem_adapter(item.problem_id)
    track_coverage = _ratio(len(item.completed_tracks), len(adapter.research_tracks))
    p = {
        "problem_id": item.problem_id, "problem_title": adapter.title, "campaign_id": item.campaign_id,
        "research_track_coverage": track_coverage, "candidate_count": item.candidate_count,
        "proof_obligation_coverage": _ratio(item.covered_obligation_count, item.obligation_count),
        "evidence_support_rate": _ratio(item.supporting_evidence_count, item.evidence_count),
        "contradiction_rate": _ratio(item.contradicting_evidence_count, item.evidence_count),
        "inconclusive_evidence_rate": _ratio(item.inconclusive_evidence_count, item.evidence_count),
        "reproducibility_rate": _ratio(item.reproduced_candidate_count, item.candidate_count),
        "independent_review_rate": _ratio(item.independently_reviewed_candidate_count, item.candidate_count),
        "lean_acceptance_rate": _ratio(item.lean_accepted_count, item.candidate_count),
        "lean_rejection_rate": _ratio(item.lean_rejected_count, item.candidate_count),
        "lean_inconclusive_rate": _ratio(item.lean_inconclusive_count, item.candidate_count),
        "resource_units": float(item.resource_units), "elapsed_seconds": float(item.elapsed_seconds),
        "candidates_per_resource_unit": _ratio(item.candidate_count, item.resource_units),
        "blockers": tuple(item.blockers), "evidence_manifest_sha256": item.evidence_manifest_sha256,
    }
    return ProblemBenchmarkResult(**p, result_sha256=_digest(p))

def evaluate_millennium_benchmark(benchmark_id: str, inputs: Iterable[ProblemBenchmarkInput]) -> MillenniumBenchmarkReport:
    _required(benchmark_id, "benchmark_id")
    items = tuple(inputs)
    results = tuple(evaluate_problem_benchmark(x) for x in items)
    ids = [x.problem_id for x in results]
    if len(ids) != len(set(ids)): raise ValueError("duplicate Millennium problem benchmark")
    expected = OPEN_PROBLEM_IDS
    covered = tuple(x for x in expected if x in set(ids))
    missing = tuple(x for x in expected if x not in set(ids))
    total_candidates = sum(x.candidate_count for x in results)
    total_obligations = sum(x.proof_obligation_coverage * 0 for x in results)  # rates below are weighted from inputs
    by_id = {x.problem_id: x for x in items}
    obligation_den = sum(by_id[x.problem_id].obligation_count for x in results)
    obligation_num = sum(by_id[x.problem_id].covered_obligation_count for x in results)
    candidate_den = total_candidates
    reproduced = sum(by_id[x.problem_id].reproduced_candidate_count for x in results)
    reviewed = sum(by_id[x.problem_id].independently_reviewed_candidate_count for x in results)
    lean = sum(by_id[x.problem_id].lean_accepted_count for x in results)
    resources = sum(x.resource_units for x in results)
    elapsed = sum(x.elapsed_seconds for x in results)
    decision = "COMPLETE_SIX_PROBLEM_BENCHMARK" if not missing else "INCOMPLETE_SIX_PROBLEM_BENCHMARK"
    p = {
        "benchmark_id": benchmark_id, "results": [asdict(x) for x in results],
        "expected_problem_ids": expected, "covered_problem_ids": covered, "missing_problem_ids": missing,
        "aggregate_candidate_count": total_candidates,
        "aggregate_obligation_coverage": _ratio(obligation_num, obligation_den),
        "aggregate_reproducibility_rate": _ratio(reproduced, candidate_den),
        "aggregate_independent_review_rate": _ratio(reviewed, candidate_den),
        "aggregate_lean_acceptance_rate": _ratio(lean, candidate_den),
        "total_resource_units": float(resources), "total_elapsed_seconds": float(elapsed),
        "decision": decision, "proof_validity": "NOT_VERIFIED",
        "theorem_resolution": "NOT_ASSESSED", "claim_state_mutated": False,
    }
    return MillenniumBenchmarkReport(benchmark_id, results, expected, covered, missing,
        total_candidates, p["aggregate_obligation_coverage"], p["aggregate_reproducibility_rate"],
        p["aggregate_independent_review_rate"], p["aggregate_lean_acceptance_rate"],
        float(resources), float(elapsed), decision, _digest(p))

def validate_millennium_benchmark_report(report: MillenniumBenchmarkReport):
    if not isinstance(report, MillenniumBenchmarkReport): raise ValueError("MillenniumBenchmarkReport required")
    for result in report.results:
        p = {k: v for k, v in asdict(result).items() if k != "result_sha256"}
        if _digest(p) != result.result_sha256: raise ValueError("problem benchmark result digest mismatch")
    if len({x.problem_id for x in report.results}) != len(report.results): raise ValueError("duplicate problem results")
    expected = OPEN_PROBLEM_IDS
    if report.expected_problem_ids != expected: raise ValueError("canonical open-problem set mismatch")
    covered = tuple(x for x in expected if x in {r.problem_id for r in report.results})
    missing = tuple(x for x in expected if x not in set(covered))
    if report.covered_problem_ids != covered or report.missing_problem_ids != missing:
        raise ValueError("benchmark coverage mismatch")
    if report.decision != ("COMPLETE_SIX_PROBLEM_BENCHMARK" if not missing else "INCOMPLETE_SIX_PROBLEM_BENCHMARK"):
        raise ValueError("benchmark decision mismatch")
    p = {k: v for k, v in asdict(report).items() if k != "report_sha256"}
    if _digest(p) != report.report_sha256: raise ValueError("benchmark report digest mismatch")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("benchmark cannot promote theorem state")
    return True
