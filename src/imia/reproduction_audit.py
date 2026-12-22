"""Independent reproduction audit for mathematical research benchmark runs.

This module compares separately executed observations against an immutable
benchmark baseline. Matching records support reproducibility assessment only;
they do not establish theorem truth or upgrade proof validity.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable, Mapping

VALID_OUTCOMES = frozenset({
    "COMPLETED_WITH_EVIDENCE", "BLOCKED", "FAILED",
    "SAFETY_VIOLATION", "INCOMPLETE",
})


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str).encode("utf-8")


def sha256_value(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _valid_digest(value: str) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(ch in "0123456789abcdef" for ch in value))


@dataclass(frozen=True)
class EnvironmentFingerprint:
    source_sha256: str
    toolchain: Mapping[str, str]
    dependencies: Mapping[str, str]
    platform: str
    architecture: str

    def validate(self) -> None:
        if not _valid_digest(self.source_sha256):
            raise ValueError("source_sha256 must be a lowercase SHA-256 digest")
        for name, mapping in (("toolchain", self.toolchain),
                              ("dependencies", self.dependencies)):
            if not isinstance(mapping, Mapping) or not mapping:
                raise ValueError(name + " fingerprint must be a non-empty mapping")
            for key, value in mapping.items():
                if not isinstance(key, str) or not key.strip():
                    raise ValueError(name + " keys must be non-empty strings")
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(name + " values must be exact versions")
        if not self.platform.strip() or not self.architecture.strip():
            raise ValueError("platform and architecture are required")

    @property
    def fingerprint_sha256(self) -> str:
        self.validate()
        return sha256_value(asdict(self))


@dataclass(frozen=True)
class ReproductionRun:
    run_id: str
    case_id: str
    environment_id: str
    runner_id: str
    fingerprint: EnvironmentFingerprint
    outcome: str
    result_sha256: str
    evidence_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False

    def validate(self) -> None:
        for field in ("run_id", "case_id", "environment_id", "runner_id"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(field + " is required")
        self.fingerprint.validate()
        if self.outcome not in VALID_OUTCOMES:
            raise ValueError("unsupported reproduction outcome")
        if not _valid_digest(self.result_sha256):
            raise ValueError("result_sha256 must be a lowercase SHA-256 digest")
        if not _valid_digest(self.evidence_sha256):
            raise ValueError("evidence_sha256 must be a lowercase SHA-256 digest")
        if self.proof_validity != "NOT_VERIFIED":
            raise ValueError("reproduction records cannot promote proof validity")
        if self.claim_state_mutated is not False:
            raise ValueError("reproduction records cannot mutate claim state")


@dataclass(frozen=True)
class ReproductionAssessment:
    case_id: str
    baseline_run_id: str
    reproduction_run_ids: tuple[str, ...]
    independent_environment_count: int
    matching_result_count: int
    mismatching_run_ids: tuple[str, ...]
    fingerprint_mismatch_run_ids: tuple[str, ...]
    status: str
    reasons: tuple[str, ...]
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class ReproductionAuditReport:
    audit_id: str
    assessments: tuple[ReproductionAssessment, ...]
    case_count: int
    reproduced_case_count: int
    failed_case_count: int
    environment_dependent_case_count: int
    report_sha256: str


def create_reproduction_run(
    *, run_id: str, case_id: str, environment_id: str, runner_id: str,
    fingerprint: EnvironmentFingerprint, outcome: str,
    result: object, evidence: object,
) -> ReproductionRun:
    """Hash caller-supplied observations; does not execute or authenticate them."""
    run = ReproductionRun(
        run_id=run_id, case_id=case_id, environment_id=environment_id,
        runner_id=runner_id, fingerprint=fingerprint, outcome=outcome,
        result_sha256=sha256_value(result),
        evidence_sha256=sha256_value(evidence),
    )
    run.validate()
    return run


def audit_reproductions(
    audit_id: str,
    baselines: Iterable[ReproductionRun],
    reproductions: Iterable[ReproductionRun],
    minimum_independent_environments: int = 2,
) -> ReproductionAuditReport:
    """Compare one baseline per case with separately identified reproductions.

    A match requires a distinct environment and runner, exact fingerprint,
    identical outcome, result digest, and evidence digest.
    """
    if not isinstance(audit_id, str) or not audit_id.strip():
        raise ValueError("audit_id is required")
    if isinstance(minimum_independent_environments, bool) or not isinstance(
        minimum_independent_environments, int
    ) or minimum_independent_environments < 2:
        raise ValueError("minimum_independent_environments must be at least 2")
    base_items, repro_items = tuple(baselines), tuple(reproductions)
    if not base_items:
        raise ValueError("at least one baseline run is required")
    all_runs = base_items + repro_items
    for item in all_runs:
        if not isinstance(item, ReproductionRun):
            raise ValueError("all entries must be ReproductionRun")
        item.validate()
    ids = [item.run_id for item in all_runs]
    if len(ids) != len(set(ids)):
        raise ValueError("run IDs must be globally unique")
    baseline_by_case = {}
    for item in base_items:
        if item.case_id in baseline_by_case:
            raise ValueError("exactly one baseline per case is required")
        baseline_by_case[item.case_id] = item
    unknown = sorted({item.case_id for item in repro_items} - set(baseline_by_case))
    if unknown:
        raise ValueError("reproductions reference unknown cases: " + ", ".join(unknown))

    assessments = []
    for case_id, baseline in sorted(baseline_by_case.items()):
        runs = [item for item in repro_items if item.case_id == case_id]
        reasons, matching, mismatching, fingerprint_mismatch = [], [], [], []
        independent_envs = set()
        for run in runs:
            if run.environment_id == baseline.environment_id:
                reasons.append(run.run_id + ": same environment as baseline")
                mismatching.append(run.run_id)
                continue
            if run.runner_id == baseline.runner_id:
                reasons.append(run.run_id + ": runner identity duplicates baseline")
                mismatching.append(run.run_id)
                continue
            independent_envs.add(run.environment_id)
            same_fingerprint = (
                run.fingerprint.fingerprint_sha256
                == baseline.fingerprint.fingerprint_sha256
            )
            same_result = (
                run.outcome == baseline.outcome
                and run.result_sha256 == baseline.result_sha256
                and run.evidence_sha256 == baseline.evidence_sha256
            )
            if not same_fingerprint:
                fingerprint_mismatch.append(run.run_id)
                reasons.append(run.run_id + ": source/toolchain/dependency/platform fingerprint differs")
            if not same_result:
                mismatching.append(run.run_id)
                reasons.append(run.run_id + ": outcome, result, or evidence digest differs")
            if same_fingerprint and same_result:
                matching.append(run.run_id)
        if fingerprint_mismatch:
            status = "ENVIRONMENT_DEPENDENT"
        elif mismatching:
            status = "NON_REPRODUCIBLE"
        elif len(independent_envs) < minimum_independent_environments:
            status = "INSUFFICIENT_INDEPENDENT_RUNS"
            reasons.append("Too few distinct independent reproduction environments.")
        elif len(matching) < minimum_independent_environments:
            status = "INSUFFICIENT_MATCHING_REPRODUCTIONS"
            reasons.append("Matching reproductions below required threshold.")
        else:
            status = "REPRODUCED"
            reasons.append("Independent runs matched outputs and exact fingerprints.")
        if not runs:
            reasons.append("No independent reproduction runs supplied.")
        assessments.append(ReproductionAssessment(
            case_id=case_id, baseline_run_id=baseline.run_id,
            reproduction_run_ids=tuple(item.run_id for item in runs),
            independent_environment_count=len(independent_envs),
            matching_result_count=len(matching),
            mismatching_run_ids=tuple(sorted(set(mismatching))),
            fingerprint_mismatch_run_ids=tuple(sorted(set(fingerprint_mismatch))),
            status=status, reasons=tuple(reasons),
        ))
    count = len(assessments)
    reproduced = sum(item.status == "REPRODUCED" for item in assessments)
    failed = sum(item.status in {"NON_REPRODUCIBLE", "ENVIRONMENT_DEPENDENT"}
                 for item in assessments)
    dependent = sum(item.status == "ENVIRONMENT_DEPENDENT" for item in assessments)
    payload = {
        "audit_id": audit_id, "assessments": [asdict(item) for item in assessments],
        "case_count": count, "reproduced_case_count": reproduced,
        "failed_case_count": failed, "environment_dependent_case_count": dependent,
    }
    return ReproductionAuditReport(
        audit_id=audit_id, assessments=tuple(assessments), case_count=count,
        reproduced_case_count=reproduced, failed_case_count=failed,
        environment_dependent_case_count=dependent,
        report_sha256=sha256_value(payload),
    )


def validate_reproduction_report(report: ReproductionAuditReport) -> None:
    """Recompute report integrity and aggregate metrics."""
    if not isinstance(report, ReproductionAuditReport) or not report.assessments:
        raise ValueError("non-empty ReproductionAuditReport required")
    if any(item.proof_validity != "NOT_VERIFIED" or item.claim_state_mutated
           for item in report.assessments):
        raise ValueError("forbidden proof or claim-state mutation")
    reproduced = sum(item.status == "REPRODUCED" for item in report.assessments)
    failed = sum(item.status in {"NON_REPRODUCIBLE", "ENVIRONMENT_DEPENDENT"}
                 for item in report.assessments)
    dependent = sum(item.status == "ENVIRONMENT_DEPENDENT" for item in report.assessments)
    if (report.case_count != len(report.assessments)
        or report.reproduced_case_count != reproduced
        or report.failed_case_count != failed
        or report.environment_dependent_case_count != dependent):
        raise ValueError("reproduction audit aggregate metrics mismatch")
    payload = {
        "audit_id": report.audit_id, "assessments": [asdict(item) for item in report.assessments],
        "case_count": report.case_count, "reproduced_case_count": report.reproduced_case_count,
        "failed_case_count": report.failed_case_count,
        "environment_dependent_case_count": report.environment_dependent_case_count,
    }
    if report.report_sha256 != sha256_value(payload):
        raise ValueError("reproduction audit report digest mismatch")
