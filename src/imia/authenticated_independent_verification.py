"""Trust-policy-bound attestations for independent mathematical review/reproduction.

HMAC signatures authenticate possession of configured keys and bind exact review
or reproduction payloads. They do not prove a natural person's identity,
institutional affiliation, reviewer competence, or mathematical correctness.
"""
from dataclasses import asdict, dataclass
import hashlib
import hmac
import json
from typing import Iterable, Mapping

from .independent_mathematical_review import (
    CaseReproductionAttestation, IndependentCaseReview,
    IndependentReviewReproductionReport,
    assess_independent_reviews_and_reproduction,
    validate_independent_review_reproduction_report,
)
from .formal_statement_registry import FormalStatementRegistry
from .mathematical_benchmark import BenchmarkReport
from .problem_benchmark_corpus import ProblemBenchmarkCorpus, CorpusEvaluation

REVIEW_SCOPE = "MATHEMATICAL_REVIEW"
REPRODUCTION_SCOPE = "REPRODUCTION_RUN"


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _signature(key: str, payload: object) -> str:
    if not isinstance(key, str) or not key:
        raise ValueError("HMAC key must be a non-empty string")
    return hmac.new(key.encode("utf-8"), _canonical(payload), hashlib.sha256).hexdigest()


@dataclass(frozen=True)
class VerificationPrincipal:
    key_id: str
    subject_id: str
    organization: str
    secret: str
    scopes: tuple[str, ...]
    revoked: bool = False

    def validate(self) -> None:
        for field in ("key_id", "subject_id", "organization", "secret"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(field + " is required")
        if not isinstance(self.scopes, tuple) or not self.scopes:
            raise ValueError("principal scopes must be a non-empty tuple")
        if len(set(self.scopes)) != len(self.scopes):
            raise ValueError("principal scopes must be unique")
        if any(x not in {REVIEW_SCOPE, REPRODUCTION_SCOPE} for x in self.scopes):
            raise ValueError("unsupported verification principal scope")
        if not isinstance(self.revoked, bool):
            raise ValueError("revoked must be boolean")


@dataclass(frozen=True)
class VerificationTrustPolicy:
    policy_id: str
    principals: tuple[VerificationPrincipal, ...]
    minimum_reviewers: int = 2
    minimum_organizations: int = 2
    minimum_reproduction_runners: int = 2
    minimum_reproduction_environments: int = 2

    def validate(self) -> None:
        if not isinstance(self.policy_id, str) or not self.policy_id.strip():
            raise ValueError("policy_id is required")
        for field in ("minimum_reviewers", "minimum_organizations",
                      "minimum_reproduction_runners", "minimum_reproduction_environments"):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 2:
                raise ValueError(field + " must be at least two")
        for item in self.principals:
            item.validate()
        ids = [x.key_id for x in self.principals]
        if len(ids) != len(set(ids)):
            raise ValueError("verification key IDs must be unique")


@dataclass(frozen=True)
class SignedReviewEvidence:
    review: IndependentCaseReview
    key_id: str
    signature: str


@dataclass(frozen=True)
class SignedReproductionEvidence:
    reproduction: CaseReproductionAttestation
    key_id: str
    signature: str


@dataclass(frozen=True)
class AuthenticatedVerificationReport:
    policy_id: str
    underlying_report: IndependentReviewReproductionReport
    authenticated_reviewer_ids: tuple[str, ...]
    authenticated_organizations: tuple[str, ...]
    authenticated_runner_ids: tuple[str, ...]
    authenticated_environment_ids: tuple[str, ...]
    signed_review_count: int
    signed_reproduction_count: int
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


def _review_payload(review: IndependentCaseReview) -> dict:
    return {"kind": "INDEPENDENT_MATHEMATICAL_REVIEW",
            "review": asdict(review)}


def _reproduction_payload(item: CaseReproductionAttestation) -> dict:
    return {"kind": "INDEPENDENT_REPRODUCTION",
            "reproduction": asdict(item)}


def sign_review(review: IndependentCaseReview, key_id: str, secret: str) -> SignedReviewEvidence:
    review.validate()
    return SignedReviewEvidence(review, key_id, _signature(secret, _review_payload(review)))


def sign_reproduction(item: CaseReproductionAttestation, key_id: str, secret: str) -> SignedReproductionEvidence:
    item.validate()
    return SignedReproductionEvidence(item, key_id, _signature(secret, _reproduction_payload(item)))


def _trusted_principal(policy: VerificationTrustPolicy, key_id: str, scope: str) -> VerificationPrincipal:
    found = [x for x in policy.principals if x.key_id == key_id]
    if len(found) != 1:
        raise ValueError("unknown verification key: " + key_id)
    principal = found[0]
    if principal.revoked:
        raise ValueError("verification key is revoked: " + key_id)
    if scope not in principal.scopes:
        raise ValueError("verification key lacks required scope: " + scope)
    return principal


def assess_authenticated_independent_verification(
    *, policy: VerificationTrustPolicy,
    corpus: ProblemBenchmarkCorpus,
    statement_registry: FormalStatementRegistry,
    benchmark_report: BenchmarkReport,
    corpus_evaluation: CorpusEvaluation,
    candidate_bindings: Iterable[object],
    signed_reviews: Iterable[SignedReviewEvidence],
    signed_reproductions: Iterable[SignedReproductionEvidence],
) -> AuthenticatedVerificationReport:
    """Verify signatures/trust policy before invoking exact-binding assessment."""
    policy.validate()
    review_items = tuple(signed_reviews)
    reproduction_items = tuple(signed_reproductions)
    verified_reviews = []
    verified_reproductions = []
    reviewer_ids, organizations, runner_ids, environment_ids = set(), set(), set(), set()
    review_ids, run_ids = set(), set()

    for envelope in review_items:
        if not isinstance(envelope, SignedReviewEvidence):
            raise ValueError("signed_reviews must contain SignedReviewEvidence")
        principal = _trusted_principal(policy, envelope.key_id, REVIEW_SCOPE)
        envelope.review.validate()
        if envelope.review.reviewer_id != principal.subject_id:
            raise ValueError("signed review subject does not match trusted principal")
        if envelope.review.organization != principal.organization:
            raise ValueError("signed review organization does not match trusted principal")
        expected = _signature(principal.secret, _review_payload(envelope.review))
        if not hmac.compare_digest(envelope.signature, expected):
            raise ValueError("review signature verification failed")
        if envelope.review.review_id in review_ids:
            raise ValueError("duplicate signed review ID")
        review_ids.add(envelope.review.review_id)
        reviewer_ids.add(principal.subject_id)
        organizations.add(principal.organization)
        verified_reviews.append(envelope.review)

    for envelope in reproduction_items:
        if not isinstance(envelope, SignedReproductionEvidence):
            raise ValueError("signed_reproductions must contain SignedReproductionEvidence")
        principal = _trusted_principal(policy, envelope.key_id, REPRODUCTION_SCOPE)
        item = envelope.reproduction
        item.validate()
        if item.run.runner_id != principal.subject_id:
            raise ValueError("reproduction runner does not match trusted principal")
        expected = _signature(principal.secret, _reproduction_payload(item))
        if not hmac.compare_digest(envelope.signature, expected):
            raise ValueError("reproduction signature verification failed")
        if item.run.run_id in run_ids:
            raise ValueError("duplicate signed reproduction run ID")
        run_ids.add(item.run.run_id)
        runner_ids.add(principal.subject_id)
        environment_ids.add(item.run.environment_id)
        verified_reproductions.append(item)

    # Review and runner identities are separate scoped roles. Distinctness is
    # evaluated per corpus case by the underlying exact-binding assessment.
    underlying = assess_independent_reviews_and_reproduction(
        corpus, statement_registry, benchmark_report, corpus_evaluation,
        candidate_bindings, verified_reviews, verified_reproductions,
        minimum_independent_reviewers=policy.minimum_reviewers,
        minimum_independent_environments=policy.minimum_reproduction_environments,
    )
    validate_independent_review_reproduction_report(underlying)

    payload = {
        "policy_id": policy.policy_id,
        "underlying_report_sha256": underlying.report_sha256,
        "authenticated_reviewer_ids": sorted(reviewer_ids),
        "authenticated_organizations": sorted(organizations),
        "authenticated_runner_ids": sorted(runner_ids),
        "authenticated_environment_ids": sorted(environment_ids),
        "signed_review_count": len(verified_reviews),
        "signed_reproduction_count": len(verified_reproductions),
        "proof_validity": "NOT_VERIFIED",
        "claim_state_mutated": False,
    }
    return AuthenticatedVerificationReport(
        policy_id=policy.policy_id, underlying_report=underlying,
        authenticated_reviewer_ids=tuple(sorted(reviewer_ids)),
        authenticated_organizations=tuple(sorted(organizations)),
        authenticated_runner_ids=tuple(sorted(runner_ids)),
        authenticated_environment_ids=tuple(sorted(environment_ids)),
        signed_review_count=len(verified_reviews),
        signed_reproduction_count=len(verified_reproductions),
        report_sha256=_digest(payload),
    )


def validate_authenticated_verification_report(report: AuthenticatedVerificationReport) -> None:
    if not isinstance(report, AuthenticatedVerificationReport):
        raise ValueError("AuthenticatedVerificationReport required")
    validate_independent_review_reproduction_report(report.underlying_report)
    if report.proof_validity != "NOT_VERIFIED" or report.claim_state_mutated:
        raise ValueError("authenticated review cannot promote proof validity or mutate claim state")
    if report.signed_review_count < 0 or report.signed_reproduction_count < 0:
        raise ValueError("signed evidence counts cannot be negative")
    if len(set(report.authenticated_reviewer_ids)) != len(report.authenticated_reviewer_ids):
        raise ValueError("duplicate authenticated reviewer identities")
    if len(set(report.authenticated_runner_ids)) != len(report.authenticated_runner_ids):
        raise ValueError("duplicate authenticated runner identities")
    payload = {
        "policy_id": report.policy_id,
        "underlying_report_sha256": report.underlying_report.report_sha256,
        "authenticated_reviewer_ids": list(report.authenticated_reviewer_ids),
        "authenticated_organizations": list(report.authenticated_organizations),
        "authenticated_runner_ids": list(report.authenticated_runner_ids),
        "authenticated_environment_ids": list(report.authenticated_environment_ids),
        "signed_review_count": report.signed_review_count,
        "signed_reproduction_count": report.signed_reproduction_count,
        "proof_validity": "NOT_VERIFIED",
        "claim_state_mutated": False,
    }
    if _digest(payload) != report.report_sha256:
        raise ValueError("authenticated verification report digest mismatch")
