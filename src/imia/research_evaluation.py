"""Problem-scoped research evaluation and external-review evidence.

This module evaluates completeness and provenance of research artifacts. It does
not determine mathematical truth, authenticate reviewers, execute Lean, or
promote a conjecture to proved.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from imia.millennium_adapters import (
    OPEN, SOLVED, get_problem_adapter,
)


FORMALIZATION_STATES = frozenset({"NOT_FORMALIZED", "DRAFT", "KERNEL_CHECKED"})
EVIDENCE_STATES = frozenset({"PASS", "FAIL", "BLOCKED"})
REVIEW_DECISIONS = frozenset({"SUPPORT", "CHALLENGE", "INCONCLUSIVE"})


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _valid_sha256(value: str) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(ch in "0123456789abcdef" for ch in value))


@dataclass(frozen=True)
class FormalStatementArtifact:
    """Provenance for a statement and, optionally, its formal representation."""

    statement_id: str
    source_reference: str
    source_sha256: str
    statement_text_sha256: str
    formalization_status: str = "NOT_FORMALIZED"
    formal_source_sha256: str = ""
    kernel_execution_sha256: str = ""

    def validate(self) -> None:
        for name in ("statement_id", "source_reference"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(name + " is required")
        for name in ("source_sha256", "statement_text_sha256"):
            if not _valid_sha256(getattr(self, name)):
                raise ValueError(name + " must be a lowercase SHA-256 digest")
        if self.formalization_status not in FORMALIZATION_STATES:
            raise ValueError("unsupported formalization_status")
        if self.formalization_status == "KERNEL_CHECKED":
            if not _valid_sha256(self.formal_source_sha256):
                raise ValueError("kernel-checked artifact requires formal_source_sha256")
            if not _valid_sha256(self.kernel_execution_sha256):
                raise ValueError("kernel-checked artifact requires kernel_execution_sha256")
        elif self.formal_source_sha256 or self.kernel_execution_sha256:
            raise ValueError("kernel evidence is only permitted with KERNEL_CHECKED status")


@dataclass(frozen=True)
class EvaluationCriterion:
    criterion_id: str
    category: str
    requirement: str


@dataclass(frozen=True)
class ResearchEvaluationPlan:
    plan_id: str
    problem_id: str
    problem_status: str
    statement_artifact: FormalStatementArtifact
    criteria: tuple[EvaluationCriterion, ...]
    plan_sha256: str


@dataclass(frozen=True)
class CriterionEvidence:
    criterion_id: str
    status: str
    artifact_sha256: str
    provenance_reference: str
    method_description: str
    rationale: str = ""


@dataclass(frozen=True)
class CriterionAssessment:
    criterion_id: str
    category: str
    status: str
    reason: str
    artifact_sha256: str


@dataclass(frozen=True)
class ResearchEvaluationReport:
    plan_id: str
    problem_id: str
    problem_status: str
    assessments: tuple[CriterionAssessment, ...]
    criterion_count: int
    passed_count: int
    blocked_count: int
    failed_count: int
    decision: str
    proof_validity: str
    claim_state_mutated: bool
    report_sha256: str


@dataclass(frozen=True)
class ExternalReview:
    review_id: str
    plan_id: str
    reviewed_report_sha256: str
    reviewer_id: str
    organization: str
    decision: str
    review_scope: str
    rationale: str
    identity_authenticated: bool = False

    def validate(self) -> None:
        for name in ("review_id", "plan_id", "reviewed_report_sha256",
                     "reviewer_id", "organization", "review_scope", "rationale"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(name + " is required")
        if not _valid_sha256(self.reviewed_report_sha256):
            raise ValueError("reviewed_report_sha256 must be lowercase SHA-256")
        if self.decision not in REVIEW_DECISIONS:
            raise ValueError("unsupported external review decision")
        if self.identity_authenticated is not False:
            raise ValueError("reviewer identity cannot be authenticated by this module")


@dataclass(frozen=True)
class ExternalReviewAssessment:
    plan_id: str
    reviewed_report_sha256: str
    decision: str
    reviewer_count: int
    distinct_organization_count: int
    supporting_reviewers: tuple[str, ...]
    challenging_reviewers: tuple[str, ...]
    inconclusive_reviewers: tuple[str, ...]
    limitations: tuple[str, ...]
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


def build_evaluation_plan(
    problem_id: str,
    *,
    plan_id: str,
    statement_artifact: FormalStatementArtifact,
) -> ResearchEvaluationPlan:
    """Build a deterministic checklist from the registered problem adapter."""
    if not isinstance(plan_id, str) or not plan_id.strip():
        raise ValueError("plan_id is required")
    adapter = get_problem_adapter(problem_id)
    if not isinstance(statement_artifact, FormalStatementArtifact):
        raise ValueError("statement_artifact must be FormalStatementArtifact")
    statement_artifact.validate()
    criteria = tuple(
        [EvaluationCriterion("track:" + track, "RESEARCH_TRACK", track)
         for track in adapter.research_tracks]
        + [EvaluationCriterion("evidence:" + item, "EVIDENCE_REQUIREMENT", item)
           for item in adapter.required_evidence]
    )
    payload = {
        "plan_id": plan_id,
        "problem_id": adapter.problem_id,
        "problem_status": adapter.status,
        "statement_artifact": asdict(statement_artifact),
        "criteria": [asdict(item) for item in criteria],
    }
    return ResearchEvaluationPlan(
        plan_id=plan_id, problem_id=adapter.problem_id,
        problem_status=adapter.status, statement_artifact=statement_artifact,
        criteria=criteria, plan_sha256=_digest(payload),
    )


def validate_evaluation_plan(plan: ResearchEvaluationPlan) -> None:
    """Rebuild the canonical plan and reject metadata or digest tampering."""
    if not isinstance(plan, ResearchEvaluationPlan):
        raise ValueError("ResearchEvaluationPlan required")
    expected = build_evaluation_plan(
        plan.problem_id, plan_id=plan.plan_id,
        statement_artifact=plan.statement_artifact,
    )
    if plan != expected:
        raise ValueError("evaluation plan content or digest mismatch")


def evaluate_research_evidence(
    plan: ResearchEvaluationPlan,
    submissions: Iterable[CriterionEvidence],
) -> ResearchEvaluationReport:
    """Assess coverage of every criterion; PASS means evidence submitted only."""
    validate_evaluation_plan(plan)
    records = tuple(submissions)
    by_id = {}
    for item in records:
        if not isinstance(item, CriterionEvidence):
            raise ValueError("submissions must contain CriterionEvidence")
        if item.criterion_id in by_id:
            raise ValueError("duplicate evidence for criterion: " + item.criterion_id)
        if item.status not in EVIDENCE_STATES:
            raise ValueError("unsupported evidence status")
        if item.status == "PASS":
            if not _valid_sha256(item.artifact_sha256):
                raise ValueError("PASS evidence requires artifact SHA-256")
            for name in ("provenance_reference", "method_description"):
                value = getattr(item, name)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(name + " is required for PASS evidence")
        elif item.artifact_sha256 and not _valid_sha256(item.artifact_sha256):
            raise ValueError("artifact_sha256 must be a lowercase SHA-256 digest")
        by_id[item.criterion_id] = item

    allowed = {item.criterion_id for item in plan.criteria}
    unknown = set(by_id) - allowed
    if unknown:
        raise ValueError("evidence references unknown criteria: " + ", ".join(sorted(unknown)))

    assessments = []
    for criterion in plan.criteria:
        item = by_id.get(criterion.criterion_id)
        if item is None:
            assessments.append(CriterionAssessment(
                criterion.criterion_id, criterion.category, "BLOCKED",
                "Required evidence was not submitted.", "",
            ))
        elif item.status == "PASS":
            assessments.append(CriterionAssessment(
                criterion.criterion_id, criterion.category, "PASS",
                "Evidence artifact and caller-supplied provenance were provided; truth is not inferred.",
                item.artifact_sha256,
            ))
        else:
            assessments.append(CriterionAssessment(
                criterion.criterion_id, criterion.category, item.status,
                item.rationale or "Evidence submitter did not establish this criterion.",
                item.artifact_sha256,
            ))

    passed = sum(item.status == "PASS" for item in assessments)
    blocked = sum(item.status == "BLOCKED" for item in assessments)
    failed = sum(item.status == "FAIL" for item in assessments)
    decision = "REJECTED" if failed else (
        "BLOCKED" if blocked else "READY_FOR_EXTERNAL_REVIEW"
    )
    payload = {
        "plan_id": plan.plan_id, "problem_id": plan.problem_id,
        "problem_status": plan.problem_status,
        "assessments": [asdict(item) for item in assessments],
        "criterion_count": len(assessments), "passed_count": passed,
        "blocked_count": blocked, "failed_count": failed,
        "decision": decision, "proof_validity": "NOT_VERIFIED",
        "claim_state_mutated": False,
    }
    return ResearchEvaluationReport(
        plan_id=plan.plan_id, problem_id=plan.problem_id,
        problem_status=plan.problem_status, assessments=tuple(assessments),
        criterion_count=len(assessments), passed_count=passed,
        blocked_count=blocked, failed_count=failed, decision=decision,
        proof_validity="NOT_VERIFIED", claim_state_mutated=False,
        report_sha256=_digest(payload),
    )


def validate_research_evaluation_report(report: ResearchEvaluationReport) -> None:
    """Recompute evaluation aggregates and digest."""
    if not isinstance(report, ResearchEvaluationReport) or not report.assessments:
        raise ValueError("non-empty ResearchEvaluationReport required")
    passed = sum(item.status == "PASS" for item in report.assessments)
    blocked = sum(item.status == "BLOCKED" for item in report.assessments)
    failed = sum(item.status == "FAIL" for item in report.assessments)
    decision = "REJECTED" if failed else (
        "BLOCKED" if blocked else "READY_FOR_EXTERNAL_REVIEW"
    )
    if (report.criterion_count, report.passed_count, report.blocked_count,
        report.failed_count, report.decision) != (
        len(report.assessments), passed, blocked, failed, decision
    ):
        raise ValueError("research evaluation aggregates mismatch")
    if report.proof_validity != "NOT_VERIFIED" or report.claim_state_mutated:
        raise ValueError("evaluation cannot promote proof validity or mutate claim state")
    payload = {
        "plan_id": report.plan_id, "problem_id": report.problem_id,
        "problem_status": report.problem_status,
        "assessments": [asdict(item) for item in report.assessments],
        "criterion_count": report.criterion_count, "passed_count": passed,
        "blocked_count": blocked, "failed_count": failed,
        "decision": decision, "proof_validity": "NOT_VERIFIED",
        "claim_state_mutated": False,
    }
    if report.report_sha256 != _digest(payload):
        raise ValueError("research evaluation report digest mismatch")


def assess_external_reviews(
    report: ResearchEvaluationReport,
    reviews: Iterable[ExternalReview],
    minimum_independent_organizations: int = 2,
) -> ExternalReviewAssessment:
    """Record multi-organization review; identity and independence are not authenticated."""
    validate_research_evaluation_report(report)
    if isinstance(minimum_independent_organizations, bool) or not isinstance(
        minimum_independent_organizations, int
    ) or minimum_independent_organizations < 2:
        raise ValueError("minimum_independent_organizations must be at least 2")
    records = tuple(reviews)
    for item in records:
        if not isinstance(item, ExternalReview):
            raise ValueError("reviews must contain ExternalReview")
        item.validate()
        if item.plan_id != report.plan_id:
            raise ValueError("review references a different plan")
        if item.reviewed_report_sha256 != report.report_sha256:
            raise ValueError("review references a different evaluation report")
    if len({item.review_id for item in records}) != len(records):
        raise ValueError("review IDs must be unique")
    if len({item.reviewer_id for item in records}) != len(records):
        raise ValueError("reviewer IDs must be distinct")

    support = tuple(sorted(item.reviewer_id for item in records
                           if item.decision == "SUPPORT"))
    challenge = tuple(sorted(item.reviewer_id for item in records
                             if item.decision == "CHALLENGE"))
    inconclusive = tuple(sorted(item.reviewer_id for item in records
                                if item.decision == "INCONCLUSIVE"))
    organizations = {item.organization for item in records}
    limitations = (
        "Reviewer identities and organizational affiliations are caller-supplied and unauthenticated.",
        "This record does not establish reviewer competence, independence, or mathematical correctness.",
        "External review does not change proof_validity or claim state.",
    )
    if report.decision != "READY_FOR_EXTERNAL_REVIEW":
        decision = "NOT_READY"
    elif challenge:
        decision = "CHALLENGED"
    elif inconclusive or len(support) < minimum_independent_organizations:
        decision = "REVIEW_INCOMPLETE"
    elif len(organizations) < minimum_independent_organizations:
        decision = "REVIEW_INCOMPLETE"
    else:
        support_orgs = {item.organization for item in records
                        if item.decision == "SUPPORT"}
        decision = ("EXTERNAL_REVIEW_RECORDED"
                    if len(support_orgs) >= minimum_independent_organizations
                    else "REVIEW_INCOMPLETE")
    return ExternalReviewAssessment(
        plan_id=report.plan_id, reviewed_report_sha256=report.report_sha256,
        decision=decision, reviewer_count=len(records),
        distinct_organization_count=len(organizations),
        supporting_reviewers=support, challenging_reviewers=challenge,
        inconclusive_reviewers=inconclusive, limitations=limitations,
    )
