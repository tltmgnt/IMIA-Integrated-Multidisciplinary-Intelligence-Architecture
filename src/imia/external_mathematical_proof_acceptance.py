"""Conservative evidence gate for external mathematical proof review.

This module validates digest-bound review-package metadata. It does not
authenticate real-world reviewers, inspect artifact bytes, run Lean, or certify
a theorem. A complete package remains unauthenticated until trusted services
verify signatures and independently replay the exact proof.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS

_SHA = re.compile(r"^[0-9a-f]{64}$")
_REQUIRED_DIGESTS = (
    "statement_sha256", "lean_source_sha256", "proof_artifact_sha256",
    "theorem_declaration_sha256", "toolchain_sha256", "environment_sha256",
    "build_sha256", "project_sha256", "axiom_audit_sha256",
    "dependency_audit_sha256", "independent_validation_sha256",
    "final_portfolio_sha256",
)
_REVIEW_DECISIONS = frozenset({"ACCEPT", "REJECT", "INCONCLUSIVE"})


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False, default=str).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value, name):
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be a lowercase SHA-256 digest")


@dataclass(frozen=True)
class ReviewerAttestation:
    reviewer_id: str
    organization: str
    review_scope: str
    decision: str
    evidence_sha256: str
    attestation_sha256: str
    findings: tuple[str, ...] = ()

    def validate(self):
        for key in ("reviewer_id", "organization", "review_scope"):
            _required(getattr(self, key), key)
        if self.decision not in _REVIEW_DECISIONS:
            raise ValueError("unsupported reviewer decision")
        _sha(self.evidence_sha256, "review evidence digest")
        _sha(self.attestation_sha256, "review attestation digest")
        if not isinstance(self.findings, tuple) or any(
            not isinstance(x, str) or not x.strip() for x in self.findings
        ):
            raise ValueError("review findings must be non-empty strings")
        if self.decision == "ACCEPT" and self.findings:
            raise ValueError("ACCEPT review cannot contain unresolved findings")
        if self.decision != "ACCEPT" and not self.findings:
            raise ValueError("non-accepting review requires findings")


@dataclass(frozen=True)
class ReplayReceipt:
    replay_id: str
    runner_id: str
    environment_id: str
    status: str
    source_sha256: str
    proof_artifact_sha256: str
    toolchain_sha256: str
    environment_sha256: str
    build_sha256: str
    project_sha256: str
    receipt_sha256: str

    def validate(self):
        for key in ("replay_id", "runner_id", "environment_id"):
            _required(getattr(self, key), key)
        if self.status not in {"KERNEL_ACCEPTED", "REJECTED", "INCONCLUSIVE"}:
            raise ValueError("unsupported replay status")
        for key in ("source_sha256", "proof_artifact_sha256", "toolchain_sha256",
                    "environment_sha256", "build_sha256", "project_sha256",
                    "receipt_sha256"):
            _sha(getattr(self, key), key)


@dataclass(frozen=True)
class ExternalProofPackage:
    problem_id: str
    package_id: str
    statement_id: str
    statement_version: int
    candidate_id: str
    statement_sha256: str
    lean_source_sha256: str
    proof_artifact_sha256: str
    theorem_declaration_sha256: str
    toolchain_sha256: str
    environment_sha256: str
    build_sha256: str
    project_sha256: str
    axiom_audit_sha256: str
    dependency_audit_sha256: str
    independent_validation_sha256: str
    final_portfolio_sha256: str
    declaration_name: str
    axiom_audit_status: str
    dependency_audit_status: str
    unresolved_obligations: tuple[str, ...]
    forbidden_constructs: tuple[str, ...]
    reviewers: tuple[ReviewerAttestation, ...]
    replays: tuple[ReplayReceipt, ...]

    def validate(self):
        if self.problem_id not in OPEN_PROBLEM_IDS:
            raise ValueError("package must target one canonical open Millennium problem")
        for key in ("package_id", "statement_id", "candidate_id", "declaration_name"):
            _required(getattr(self, key), key)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be a positive integer")
        for key in _REQUIRED_DIGESTS:
            _sha(getattr(self, key), key)
        if self.axiom_audit_status != "CONFORMANT":
            raise ValueError("axiom audit is not conformant")
        if self.dependency_audit_status != "CLOSED":
            raise ValueError("dependency audit is not closed")
        for key in ("unresolved_obligations", "forbidden_constructs"):
            values = getattr(self, key)
            if not isinstance(values, tuple) or any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(key + " must be a tuple of non-empty strings")
        if self.unresolved_obligations:
            raise ValueError("unresolved proof obligations block package completion")
        if self.forbidden_constructs:
            raise ValueError("forbidden proof constructs block package completion")
        if not isinstance(self.reviewers, tuple) or not all(isinstance(x, ReviewerAttestation) for x in self.reviewers):
            raise ValueError("reviewers must be ReviewerAttestation records")
        for item in self.reviewers:
            item.validate()
        if len({x.reviewer_id for x in self.reviewers}) < 2:
            raise ValueError("at least two distinct reviewer declarations are required")
        if len({x.organization for x in self.reviewers}) < 2:
            raise ValueError("reviewers must declare at least two organizations")
        if any(x.decision != "ACCEPT" for x in self.reviewers):
            raise ValueError("rejected or inconclusive reviewer decision blocks package")
        if len({x.evidence_sha256 for x in self.reviewers}) != len(self.reviewers):
            raise ValueError("review evidence digests must be unique")
        if not isinstance(self.replays, tuple) or not all(isinstance(x, ReplayReceipt) for x in self.replays):
            raise ValueError("replays must be ReplayReceipt records")
        for item in self.replays:
            item.validate()
            expected = (self.lean_source_sha256, self.proof_artifact_sha256,
                        self.toolchain_sha256, self.environment_sha256,
                        self.build_sha256, self.project_sha256)
            actual = (item.source_sha256, item.proof_artifact_sha256,
                      item.toolchain_sha256, item.environment_sha256,
                      item.build_sha256, item.project_sha256)
            if actual != expected:
                raise ValueError("replay receipt does not bind the exact package artifacts and environment")
        if len({x.replay_id for x in self.replays}) < 2:
            raise ValueError("at least two distinct replay declarations are required")
        if len({x.runner_id for x in self.replays}) < 2:
            raise ValueError("at least two distinct runner declarations are required")
        if len({x.environment_id for x in self.replays}) < 2:
            raise ValueError("at least two distinct replay environments are required")
        if any(x.status != "KERNEL_ACCEPTED" for x in self.replays):
            raise ValueError("rejected or inconclusive replay blocks package")


@dataclass(frozen=True)
class ProblemAcceptanceAssessment:
    problem_id: str
    package_id: str
    decision: str
    reviewer_count: int
    organization_count: int
    replay_count: int
    runner_count: int
    environment_count: int
    package_sha256: str
    blockers: tuple[str, ...]
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class ExternalProofAcceptanceReport:
    portfolio_id: str
    final_portfolio_sha256: str
    expected_problem_ids: tuple[str, ...]
    assessments: tuple[ProblemAcceptanceAssessment, ...]
    complete_package_count: int
    blocked_package_count: int
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def evaluate_external_proof_acceptance(portfolio_id: str, final_portfolio_sha256: str,
                                       packages: Iterable[ExternalProofPackage]) -> ExternalProofAcceptanceReport:
    _required(portfolio_id, "portfolio_id")
    _sha(final_portfolio_sha256, "final_portfolio_sha256")
    rows = tuple(packages)
    by_problem = {}
    for row in rows:
        row.validate()
        if row.problem_id in by_problem:
            raise ValueError("duplicate package for a problem")
        if row.final_portfolio_sha256 != final_portfolio_sha256:
            raise ValueError("package is not bound to the exact final portfolio report")
        by_problem[row.problem_id] = row
    if set(by_problem) != set(OPEN_PROBLEM_IDS) or len(rows) != len(OPEN_PROBLEM_IDS):
        raise ValueError("exactly one package for each of the six open problems is required")
    results = []
    for problem_id in OPEN_PROBLEM_IDS:
        row = by_problem[problem_id]
        package_payload = asdict(row)
        package_sha = _digest(package_payload)
        results.append(ProblemAcceptanceAssessment(
            problem_id, row.package_id,
            "COMPLETE_UNAUTHENTICATED_REVIEW_PACKAGE",
            len(row.reviewers), len({x.organization for x in row.reviewers}),
            len(row.replays), len({x.runner_id for x in row.replays}),
            len({x.environment_id for x in row.replays}), package_sha, ()))
    payload = {
        "portfolio_id": portfolio_id, "final_portfolio_sha256": final_portfolio_sha256,
        "expected_problem_ids": OPEN_PROBLEM_IDS,
        "assessments": [asdict(x) for x in results],
        "complete_package_count": len(results), "blocked_package_count": 0,
        "decision": "SIX_PACKAGES_COMPLETE_UNAUTHENTICATED_REVIEW_ONLY",
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    report = ExternalProofAcceptanceReport(
        portfolio_id, final_portfolio_sha256, OPEN_PROBLEM_IDS, tuple(results),
        len(results), 0, payload["decision"], _digest(payload))
    validate_external_proof_acceptance_report(report)
    return report


def validate_external_proof_acceptance_report(report):
    if not isinstance(report, ExternalProofAcceptanceReport):
        raise ValueError("ExternalProofAcceptanceReport required")
    _required(report.portfolio_id, "portfolio_id")
    _sha(report.final_portfolio_sha256, "final_portfolio_sha256")
    if report.expected_problem_ids != OPEN_PROBLEM_IDS:
        raise ValueError("canonical six-problem registry mismatch")
    if tuple(x.problem_id for x in report.assessments) != OPEN_PROBLEM_IDS:
        raise ValueError("assessments must cover all six problems in canonical order")
    for item in report.assessments:
        if item.decision != "COMPLETE_UNAUTHENTICATED_REVIEW_PACKAGE" or item.blockers:
            raise ValueError("unsupported or blocked assessment")
        if (item.proof_validity, item.theorem_resolution, item.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
            raise ValueError("assessment violates proof-state invariants")
        for count in (item.reviewer_count, item.organization_count, item.replay_count,
                      item.runner_count, item.environment_count):
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise ValueError("assessment counts must be non-negative integers")
        _sha(item.package_sha256, "package_sha256")
    if report.complete_package_count != 6 or report.blocked_package_count != 0:
        raise ValueError("portfolio package counts mismatch")
    if report.decision != "SIX_PACKAGES_COMPLETE_UNAUTHENTICATED_REVIEW_ONLY":
        raise ValueError("unsupported portfolio decision")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("portfolio cannot promote theorem proof state")
    payload = {k: v for k, v in asdict(report).items() if k != "report_sha256"}
    if _digest(payload) != report.report_sha256:
        raise ValueError("report digest mismatch")
    return True
