"""Integrated, read-only proof acceptance-readiness gate.

This gate joins formal integrity, authenticated kernel attestation, independent
kernel replay, signed environment assessment, benchmark linkage, and independent
mathematical review. Its positive result is readiness for external final review,
not theorem acceptance or a claim that a Millennium Problem is solved.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable, Mapping

from .proof_integrity_gate import ProofIntegrityAssessment
from .lean_kernel_attestation import SignedKernelAttestation
from .independent_kernel_replay import (
    IndependentReplayRecord, IndependentReplayRegistry,
    validate_independent_replay_registry,
)
from .reproducible_execution_environment import (
    EnvironmentAssessment, EnvironmentAssessmentRegistry,
    validate_environment_assessment_registry,
)
from .independent_mathematical_review import (
    IndependentReviewReproductionReport,
    validate_independent_review_reproduction_report,
)

DECISIONS = frozenset({
    "ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW", "BLOCKED", "REJECTED",
})


def _canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False, default=str,
    ).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _valid_sha(value: object) -> bool:
    return (
        isinstance(value, str) and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


@dataclass(frozen=True)
class IntegratedAcceptanceCase:
    case_id: str
    claim_id: str
    candidate_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    certificate_id: str
    benchmark_report_sha256: str
    benchmark_result_sha256: str
    review_report_sha256: str
    replay_id: str
    attestation_id: str
    environment_assessment_sha256: str
    allowed_axioms: tuple[str, ...] = ()
    minimum_supporting_reviewers: int = 2

    def validate(self) -> None:
        for name in (
            "case_id", "claim_id", "candidate_id", "statement_id",
            "certificate_id", "replay_id", "attestation_id",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(name + " is required")
        if (isinstance(self.statement_version, bool)
                or not isinstance(self.statement_version, int)
                or self.statement_version < 1):
            raise ValueError("statement_version must be positive")
        for name in (
            "statement_sha256", "source_sha256", "benchmark_report_sha256",
            "benchmark_result_sha256", "review_report_sha256",
            "environment_assessment_sha256",
        ):
            if not _valid_sha(getattr(self, name)):
                raise ValueError(name + " must be lowercase SHA-256")
        if (isinstance(self.minimum_supporting_reviewers, bool)
                or not isinstance(self.minimum_supporting_reviewers, int)
                or self.minimum_supporting_reviewers < 2):
            raise ValueError("minimum_supporting_reviewers must be at least 2")
        if (not isinstance(self.allowed_axioms, tuple)
                or any(not isinstance(x, str) or not x.strip() for x in self.allowed_axioms)
                or len(set(self.allowed_axioms)) != len(self.allowed_axioms)):
            raise ValueError("allowed_axioms must be a unique tuple of non-empty strings")


@dataclass(frozen=True)
class IntegratedAcceptanceAssessment:
    case_id: str
    claim_id: str
    candidate_id: str
    decision: str
    blockers: tuple[str, ...]
    evidence_digests: tuple[tuple[str, str], ...]
    supporting_reviewers: tuple[str, ...]
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False
    assessment_sha256: str = ""


@dataclass(frozen=True)
class IntegratedAcceptanceReport:
    workflow_id: str
    assessments: tuple[IntegratedAcceptanceAssessment, ...]
    case_count: int
    eligible_count: int
    blocked_count: int
    rejected_count: int
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class IntegratedAcceptanceRegistry:
    reports: tuple[IntegratedAcceptanceReport, ...] = ()


def _review_report_payload(report: IndependentReviewReproductionReport) -> dict:
    return {
        "benchmark_id": report.benchmark_id,
        "corpus_sha256": report.corpus_sha256,
        "benchmark_report_sha256": report.benchmark_report_sha256,
        "corpus_evaluation_status": report.corpus_evaluation_status,
        "assessments": [asdict(item) for item in report.assessments],
        "case_count": report.case_count,
        "review_ready_case_count": report.review_ready_case_count,
        "reproduced_case_count": report.reproduced_case_count,
        "blocked_case_count": report.blocked_case_count,
        "challenged_case_count": report.challenged_case_count,
        "rejected_case_count": report.rejected_case_count,
        "proof_validity": "NOT_VERIFIED",
        "claim_state_mutated": False,
    }


def assess_integrated_proof_acceptance(
    workflow_id: str,
    cases: Iterable[IntegratedAcceptanceCase],
    proof_integrity_assessments: Iterable[ProofIntegrityAssessment],
    attestations: Mapping[str, SignedKernelAttestation],
    replays: Iterable[IndependentReplayRecord],
    environments: Iterable[EnvironmentAssessment],
    review_report: IndependentReviewReproductionReport,
) -> IntegratedAcceptanceReport:
    """Join all evidence and return review readiness without promoting proof state.

    The environment assessment is the upstream verifier's authenticated result;
    this gate verifies its digest and bindings but does not re-measure a runner.
    Reviewer and organization identities remain assertions from the review
    workflow, not authenticated human identities.
    """
    if not isinstance(workflow_id, str) or not workflow_id.strip():
        raise ValueError("workflow_id is required")
    if not isinstance(review_report, IndependentReviewReproductionReport):
        raise ValueError("IndependentReviewReproductionReport required")
    validate_independent_review_reproduction_report(review_report)
    if review_report.report_sha256 != _digest(_review_report_payload(review_report)):
        raise ValueError("review report digest mismatch")

    case_items = tuple(cases)
    integrity_items = tuple(proof_integrity_assessments)
    replay_items = tuple(replays)
    environment_items = tuple(environments)
    if not case_items:
        raise ValueError("at least one integrated acceptance case is required")
    for item in case_items:
        if not isinstance(item, IntegratedAcceptanceCase):
            raise ValueError("cases must contain IntegratedAcceptanceCase")
        item.validate()
    if len({x.case_id for x in case_items}) != len(case_items):
        raise ValueError("case IDs must be unique")
    if len({x.claim_id for x in case_items}) != len(case_items):
        raise ValueError("each claim may appear only once per workflow")

    for item in integrity_items:
        if not isinstance(item, ProofIntegrityAssessment):
            raise ValueError("proof integrity inputs must be ProofIntegrityAssessment")
    if len({x.claim_id for x in integrity_items}) != len(integrity_items):
        raise ValueError("multiple proof integrity assessments for one claim")
    integrity_by_claim = {x.claim_id: x for x in integrity_items}

    replay_registry = IndependentReplayRegistry(replay_items)
    validate_independent_replay_registry(replay_registry)
    replay_by_id = {x.replay_id: x for x in replay_items}
    if len(replay_by_id) != len(replay_items):
        raise ValueError("duplicate replay IDs")

    environment_registry = EnvironmentAssessmentRegistry(environment_items)
    validate_environment_assessment_registry(environment_registry)
    environment_by_id = {x.assessment_sha256: x for x in environment_items}
    if len(environment_by_id) != len(environment_items):
        raise ValueError("duplicate environment assessment digests")

    if not isinstance(attestations, Mapping):
        raise ValueError("attestations must be keyed by attestation ID")
    for key, value in attestations.items():
        if not isinstance(value, SignedKernelAttestation):
            raise ValueError("attestation mapping contains an invalid value")
        if key != value.payload.attestation_id:
            raise ValueError("attestation mapping key does not match attestation ID")

    review_by_case = {x.case_id: x for x in review_report.assessments}
    if len(review_by_case) != len(review_report.assessments):
        raise ValueError("review report contains duplicate case IDs")

    assessments = []
    for case in sorted(case_items, key=lambda item: item.case_id):
        blockers = []
        integrity = integrity_by_claim.get(case.claim_id)
        replay = replay_by_id.get(case.replay_id)
        environment = environment_by_id.get(case.environment_assessment_sha256)
        attestation = attestations.get(case.attestation_id)
        review = review_by_case.get(case.case_id)

        if case.benchmark_report_sha256 != review_report.benchmark_report_sha256:
            blockers.append("benchmark report digest does not match independent review report")
        if case.review_report_sha256 != review_report.report_sha256:
            blockers.append("independent review report digest mismatch")
        if review is None:
            blockers.append("case is absent from independent review report")
        else:
            if review.statement_id != case.statement_id or review.statement_version != case.statement_version:
                blockers.append("review statement identity/version mismatch")
            if review.candidate_id != case.candidate_id:
                blockers.append("review candidate identity mismatch")
            if review.benchmark_result_sha256 != case.benchmark_result_sha256:
                blockers.append("review benchmark result digest mismatch")
            if review.review_status == "REJECTED":
                blockers.append("independent mathematical review rejected the candidate")
            elif review.review_status != "REVIEW_READY":
                blockers.append("independent mathematical review is not ready")
            if review.reproduction_status != "REPRODUCED":
                blockers.append("independent reproduction is not confirmed")
            if len(set(review.supporting_reviewers)) < case.minimum_supporting_reviewers:
                blockers.append("insufficient distinct supporting reviewer IDs")
            if review.challenging_reviewers or review.inconclusive_reviewers or review.rejecting_reviewers:
                blockers.append("challenge, inconclusive, or rejection remains in review history")
            if review.unresolved_issues:
                blockers.append("independent review/reproduction report has unresolved issues")
            if review.proof_validity != "NOT_VERIFIED" or review.claim_state_mutated:
                blockers.append("review assessment violates proof-state invariants")

        if integrity is None:
            blockers.append("formal proof integrity assessment is missing")
        else:
            if integrity.certificate_id != case.certificate_id or integrity.claim_id != case.claim_id:
                blockers.append("proof integrity certificate/claim binding mismatch")
            if integrity.decision != "ELIGIBLE_FOR_FINAL_REVIEW":
                blockers.append("formal proof integrity gate is blocked")
            if not integrity.formal_check_id or not integrity.traceability_review_id:
                blockers.append("formal check or traceability review identity is missing")
            if integrity.unresolved_dependencies:
                blockers.append("formal proof dependency obligations remain unresolved")
            if set(integrity.audited_axioms) - set(case.allowed_axioms):
                blockers.append("formal proof uses axioms outside the case policy")
            if integrity.proof_validity != "NOT_VERIFIED" or integrity.claim_state_mutated:
                blockers.append("proof integrity assessment violates proof-state invariants")

        if replay is None:
            blockers.append("independent kernel replay record is missing")
        else:
            if replay.status != "INDEPENDENT_REPLAY_CONFIRMED":
                blockers.append("independent kernel replay is not confirmed")
            if replay.candidate_id != case.candidate_id:
                blockers.append("replay candidate identity mismatch")
            if replay.statement_id != case.statement_id or replay.statement_version != case.statement_version:
                blockers.append("replay statement identity/version mismatch")
            if replay.source_sha256 != case.source_sha256:
                blockers.append("replay source digest mismatch")
            if replay.original_attestation_id != case.attestation_id:
                blockers.append("replay is not bound to the supplied original attestation")
            if replay.proof_validity != "NOT_VERIFIED" or replay.claim_state_mutated:
                blockers.append("replay violates proof-state invariants")

        if attestation is None:
            blockers.append("authenticated original kernel attestation is missing")
        else:
            payload = attestation.payload
            if payload.attestation_id != case.attestation_id:
                blockers.append("attestation ID mismatch")
            if payload.candidate_id != case.candidate_id:
                blockers.append("attestation candidate mismatch")
            if payload.statement_id != case.statement_id or payload.statement_version != case.statement_version:
                blockers.append("attestation statement identity/version mismatch")
            if payload.statement_sha256 != case.statement_sha256 or payload.source_sha256 != case.source_sha256:
                blockers.append("attestation statement/source digest mismatch")
            if payload.kernel_outcome != "KERNEL_ACCEPTED" or payload.kernel_returncode != 0:
                blockers.append("original kernel attestation did not record acceptance")

        if environment is None:
            blockers.append("matching environment assessment is missing")
        else:
            if environment.replay_id != case.replay_id:
                blockers.append("environment assessment replay binding mismatch")
            if environment.status != "ENVIRONMENT_ATTESTED" or not environment.authenticated:
                blockers.append("execution environment is not authenticated and attested")
            if environment.proof_validity != "NOT_VERIFIED" or environment.claim_state_mutated:
                blockers.append("environment assessment violates proof-state invariants")

        decision = (
            "REJECTED" if review is not None and review.review_status == "REJECTED"
            else "BLOCKED" if blockers
            else "ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW"
        )
        evidence = tuple(sorted((
            ("benchmark_report_sha256", case.benchmark_report_sha256),
            ("benchmark_result_sha256", case.benchmark_result_sha256),
            ("review_report_sha256", case.review_report_sha256),
            ("source_sha256", case.source_sha256),
            ("statement_sha256", case.statement_sha256),
            ("environment_assessment_sha256", case.environment_assessment_sha256),
        )))
        provisional = IntegratedAcceptanceAssessment(
            case_id=case.case_id, claim_id=case.claim_id,
            candidate_id=case.candidate_id, decision=decision,
            blockers=tuple(sorted(set(blockers))), evidence_digests=evidence,
            supporting_reviewers=tuple(sorted(review.supporting_reviewers)) if review else (),
        )
        assessments.append(IntegratedAcceptanceAssessment(
            **{**asdict(provisional), "assessment_sha256": _digest(asdict(provisional))}
        ))

    count = len(assessments)
    eligible = sum(x.decision == "ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW" for x in assessments)
    rejected = sum(x.decision == "REJECTED" for x in assessments)
    blocked = count - eligible - rejected
    payload = {
        "workflow_id": workflow_id,
        "assessments": [asdict(x) for x in assessments],
        "case_count": count, "eligible_count": eligible,
        "blocked_count": blocked, "rejected_count": rejected,
        "proof_validity": "NOT_VERIFIED", "claim_state_mutated": False,
    }
    return IntegratedAcceptanceReport(
        workflow_id=workflow_id, assessments=tuple(assessments),
        case_count=count, eligible_count=eligible, blocked_count=blocked,
        rejected_count=rejected, report_sha256=_digest(payload),
    )


def append_integrated_acceptance_report(
    registry: IntegratedAcceptanceRegistry,
    report: IntegratedAcceptanceReport,
) -> IntegratedAcceptanceRegistry:
    validate_integrated_acceptance_registry(registry)
    if not isinstance(report, IntegratedAcceptanceReport):
        raise ValueError("IntegratedAcceptanceReport required")
    if report.workflow_id in {x.workflow_id for x in registry.reports}:
        raise ValueError("duplicate workflow_id")
    payload = {
        "workflow_id": report.workflow_id,
        "assessments": [asdict(x) for x in report.assessments],
        "case_count": report.case_count, "eligible_count": report.eligible_count,
        "blocked_count": report.blocked_count, "rejected_count": report.rejected_count,
        "proof_validity": report.proof_validity,
        "claim_state_mutated": report.claim_state_mutated,
    }
    if _digest(payload) != report.report_sha256:
        raise ValueError("integrated acceptance report digest mismatch")
    updated = IntegratedAcceptanceRegistry(registry.reports + (report,))
    validate_integrated_acceptance_registry(updated)
    return updated


def validate_integrated_acceptance_registry(registry: IntegratedAcceptanceRegistry) -> None:
    if not isinstance(registry, IntegratedAcceptanceRegistry):
        raise ValueError("IntegratedAcceptanceRegistry required")
    ids = set()
    for report in registry.reports:
        if report.workflow_id in ids:
            raise ValueError("duplicate workflow_id")
        ids.add(report.workflow_id)
        if report.proof_validity != "NOT_VERIFIED" or report.claim_state_mutated:
            raise ValueError("integrated acceptance cannot promote proof validity or mutate claims")
        expected = (
            len(report.assessments),
            sum(x.decision == "ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW" for x in report.assessments),
            sum(x.decision == "BLOCKED" for x in report.assessments),
            sum(x.decision == "REJECTED" for x in report.assessments),
        )
        if expected != (report.case_count, report.eligible_count, report.blocked_count, report.rejected_count):
            raise ValueError("integrated acceptance aggregate metrics mismatch")
        for item in report.assessments:
            if item.decision not in DECISIONS:
                raise ValueError("unsupported integrated acceptance decision")
            if item.proof_validity != "NOT_VERIFIED" or item.claim_state_mutated:
                raise ValueError("case assessment violates proof-state invariants")
            if _digest({**asdict(item), "assessment_sha256": ""}) != item.assessment_sha256:
                raise ValueError("integrated acceptance assessment digest mismatch")
        payload = {
            "workflow_id": report.workflow_id,
            "assessments": [asdict(x) for x in report.assessments],
            "case_count": report.case_count, "eligible_count": report.eligible_count,
            "blocked_count": report.blocked_count, "rejected_count": report.rejected_count,
            "proof_validity": "NOT_VERIFIED", "claim_state_mutated": False,
        }
        if _digest(payload) != report.report_sha256:
            raise ValueError("integrated acceptance report digest mismatch")
