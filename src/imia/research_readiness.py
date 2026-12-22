"""Read-only research readiness and final acceptance workflow.

Readiness means evidence is complete enough for independent human review.
It never means that a mathematical claim is proved or accepted.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable, Mapping


REVIEW_DECISIONS = frozenset({"APPROVED", "REJECTED", "INCONCLUSIVE", "PENDING"})
TERMINAL_REJECTIONS = frozenset({"REJECTED", "INCONCLUSIVE"})


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str).encode("utf-8")


def _sha256(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


@dataclass(frozen=True)
class FinalReviewerDecision:
    review_id: str
    case_id: str
    reviewer_id: str
    decision: str
    reviewed_artifact_sha256: str
    rationale: str

    def validate(self):
        for name in ("review_id", "case_id", "reviewer_id", "rationale"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(name + " is required")
        if self.decision not in REVIEW_DECISIONS:
            raise ValueError("unsupported reviewer decision")
        if (not isinstance(self.reviewed_artifact_sha256, str)
                or len(self.reviewed_artifact_sha256) != 64
                or any(c not in "0123456789abcdef" for c in self.reviewed_artifact_sha256)):
            raise ValueError("reviewed_artifact_sha256 must be lowercase SHA-256")


@dataclass(frozen=True)
class ReadinessCaseInput:
    case_id: str
    claim_id: str
    benchmark_result_sha256: str
    reproduction_report_sha256: str
    proof_integrity_decision: str
    proof_validity: str
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class ReadinessCaseAssessment:
    case_id: str
    claim_id: str
    decision: str
    reasons: tuple[str, ...]
    approved_reviewer_ids: tuple[str, ...]
    rejected_reviewer_ids: tuple[str, ...]
    inconclusive_reviewer_ids: tuple[str, ...]
    pending_reviewer_ids: tuple[str, ...]
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class ResearchReadinessReport:
    workflow_id: str
    assessments: tuple[ReadinessCaseAssessment, ...]
    case_count: int
    ready_for_review_count: int
    blocked_count: int
    rejected_count: int
    report_sha256: str


def _validate_digest(value, name):
    if (not isinstance(value, str) or len(value) != 64
            or any(c not in "0123456789abcdef" for c in value)):
        raise ValueError(name + " must be lowercase SHA-256")


def assess_research_readiness(
    workflow_id: str,
    cases: Iterable[ReadinessCaseInput],
    benchmark_report,
    reproduction_report,
    proof_integrity_assessments: Iterable[object],
    reviewer_decisions: Iterable[FinalReviewerDecision],
    minimum_approved_reviewers: int = 2,
) -> ResearchReadinessReport:
    """Join evidence from Milestones 146-147 and reviewer records.

    Inputs are snapshots; this function does not update proof registries,
    benchmark results, claim states, or review records.
    """
    if not isinstance(workflow_id, str) or not workflow_id.strip():
        raise ValueError("workflow_id is required")
    if isinstance(minimum_approved_reviewers, bool) or not isinstance(
        minimum_approved_reviewers, int
    ) or minimum_approved_reviewers < 1:
        raise ValueError("minimum_approved_reviewers must be positive")

    case_items = tuple(cases)
    integrity_items = tuple(proof_integrity_assessments)
    reviews = tuple(reviewer_decisions)
    if not case_items:
        raise ValueError("at least one readiness case is required")
    if len({item.case_id for item in case_items}) != len(case_items):
        raise ValueError("readiness case IDs must be unique")
    for review in reviews:
        if not isinstance(review, FinalReviewerDecision):
            raise ValueError("reviewer decisions must be FinalReviewerDecision")
        review.validate()
    if len({item.review_id for item in reviews}) != len(reviews):
        raise ValueError("review IDs must be unique")

    benchmark_by_id = {item.case_id: item for item in benchmark_report.case_results}
    reproduction_by_id = {item.case_id: item for item in reproduction_report.assessments}
    integrity_by_claim = {}
    for item in integrity_items:
        claim_id = getattr(item, "claim_id", None)
        if not isinstance(claim_id, str) or not claim_id:
            raise ValueError("integrity assessment missing claim_id")
        if claim_id in integrity_by_claim:
            raise ValueError("multiple integrity assessments for claim: " + claim_id)
        integrity_by_claim[claim_id] = item

    assessments = []
    for case in sorted(case_items, key=lambda item: item.case_id):
        _validate_digest(case.benchmark_result_sha256, "benchmark_result_sha256")
        _validate_digest(case.reproduction_report_sha256, "reproduction_report_sha256")
        reasons = []
        benchmark = benchmark_by_id.get(case.case_id)
        reproduction = reproduction_by_id.get(case.case_id)
        integrity = integrity_by_claim.get(case.claim_id)

        if benchmark is None:
            reasons.append("Benchmark case result is missing.")
        else:
            if benchmark.result_sha256 != case.benchmark_result_sha256:
                reasons.append("Benchmark result digest does not match readiness input.")
            if benchmark.outcome != "COMPLETED_WITH_EVIDENCE":
                reasons.append("Benchmark outcome is not COMPLETED_WITH_EVIDENCE: " + benchmark.outcome)
            if benchmark.safety_violations:
                reasons.append("Benchmark reports safety violations.")
            if any(stage.status != "PASS" or not stage.evidence_sha256
                   for stage in benchmark.stage_results):
                reasons.append("One or more required benchmark stages lack PASS status or evidence.")

        if reproduction is None:
            reasons.append("Independent reproduction assessment is missing.")
        else:
            if reproduction_report.report_sha256 != case.reproduction_report_sha256:
                reasons.append("Reproduction report digest does not match readiness input.")
            if reproduction.status != "REPRODUCED":
                reasons.append("Reproduction status is not REPRODUCED: " + reproduction.status)

        if integrity is None:
            reasons.append("Formal proof integrity assessment is missing.")
        else:
            if getattr(integrity, "decision", None) != "ELIGIBLE_FOR_FINAL_REVIEW":
                reasons.append("Formal proof integrity gate is not eligible for final review.")
            if getattr(integrity, "proof_validity", "NOT_VERIFIED") != "NOT_VERIFIED":
                reasons.append("Integrity assessment attempted to promote proof validity.")
            if getattr(integrity, "claim_state_mutated", True) is not False:
                reasons.append("Integrity assessment indicates claim-state mutation.")

        if case.proof_integrity_decision != "ELIGIBLE_FOR_FINAL_REVIEW":
            reasons.append("Declared proof integrity decision is not eligible.")
        if case.proof_validity != "NOT_VERIFIED":
            reasons.append("Readiness input must preserve proof_validity=NOT_VERIFIED.")
        if case.claim_state_mutated is not False:
            reasons.append("Readiness input indicates claim-state mutation.")

        case_reviews = [item for item in reviews if item.case_id == case.case_id]
        if any(item.reviewed_artifact_sha256 != case.benchmark_result_sha256
               for item in case_reviews):
            reasons.append("A reviewer decision references a different benchmark artifact.")
        reviewer_ids = [item.reviewer_id for item in case_reviews]
        if len(reviewer_ids) != len(set(reviewer_ids)):
            reasons.append("Reviewer identities must be distinct within a case.")
        rejected = tuple(sorted(item.reviewer_id for item in case_reviews
                                if item.decision == "REJECTED"))
        inconclusive = tuple(sorted(item.reviewer_id for item in case_reviews
                                    if item.decision == "INCONCLUSIVE"))
        approved = tuple(sorted(item.reviewer_id for item in case_reviews
                                if item.decision == "APPROVED"))
        pending = tuple(sorted(item.reviewer_id for item in case_reviews
                               if item.decision == "PENDING"))

        if rejected:
            decision = "REJECTED"
            reasons.append("At least one independent reviewer rejected the case.")
        elif inconclusive:
            decision = "BLOCKED"
            reasons.append("At least one reviewer marked the case inconclusive.")
        elif reasons:
            decision = "BLOCKED"
        elif pending or len(approved) < minimum_approved_reviewers:
            decision = "BLOCKED"
            reasons.append("Required independent approvals are incomplete.")
        else:
            decision = "READY_FOR_REVIEW"
            reasons.append("Evidence gates and reviewer threshold satisfied; this is not proof acceptance.")

        assessments.append(ReadinessCaseAssessment(
            case_id=case.case_id, claim_id=case.claim_id, decision=decision,
            reasons=tuple(reasons), approved_reviewer_ids=approved,
            rejected_reviewer_ids=rejected, inconclusive_reviewer_ids=inconclusive,
            pending_reviewer_ids=pending,
        ))

    count = len(assessments)
    ready = sum(item.decision == "READY_FOR_REVIEW" for item in assessments)
    blocked = sum(item.decision == "BLOCKED" for item in assessments)
    rejected = sum(item.decision == "REJECTED" for item in assessments)
    payload = {
        "workflow_id": workflow_id,
        "assessments": [asdict(item) for item in assessments],
        "case_count": count, "ready_for_review_count": ready,
        "blocked_count": blocked, "rejected_count": rejected,
    }
    return ResearchReadinessReport(
        workflow_id=workflow_id, assessments=tuple(assessments),
        case_count=count, ready_for_review_count=ready,
        blocked_count=blocked, rejected_count=rejected,
        report_sha256=_sha256(payload),
    )


def validate_research_readiness_report(report: ResearchReadinessReport) -> None:
    """Recompute readiness aggregates and report digest."""
    if not isinstance(report, ResearchReadinessReport) or not report.assessments:
        raise ValueError("non-empty ResearchReadinessReport required")
    if any(item.proof_validity != "NOT_VERIFIED" or item.claim_state_mutated
           for item in report.assessments):
        raise ValueError("readiness report contains forbidden proof/claim mutation")
    count = len(report.assessments)
    ready = sum(item.decision == "READY_FOR_REVIEW" for item in report.assessments)
    blocked = sum(item.decision == "BLOCKED" for item in report.assessments)
    rejected = sum(item.decision == "REJECTED" for item in report.assessments)
    if (report.case_count, report.ready_for_review_count,
        report.blocked_count, report.rejected_count) != (
        count, ready, blocked, rejected
    ):
        raise ValueError("readiness aggregate metrics mismatch")
    payload = {
        "workflow_id": report.workflow_id,
        "assessments": [asdict(item) for item in report.assessments],
        "case_count": count, "ready_for_review_count": ready,
        "blocked_count": blocked, "rejected_count": rejected,
    }
    if report.report_sha256 != _sha256(payload):
        raise ValueError("readiness report digest mismatch")
