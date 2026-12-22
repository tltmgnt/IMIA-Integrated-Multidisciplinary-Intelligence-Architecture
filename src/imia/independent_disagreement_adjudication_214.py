"""Milestone 214: independent, digest-bound disagreement adjudication.

This module records reviewer decisions; it does not decide mathematical truth.
Authentication, authorization, conflict checks, independence and nonce durability
are deployment-provided trust services and fail closed when absent.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import hashlib
import json
import re
from typing import Callable, Iterable

_SHA = re.compile(r"^[0-9a-f]{64}$")
_DECISIONS = frozenset({"UPHELD", "DISMISSED", "INCONCLUSIVE"})
PROOF_VALIDITY = "NOT_VERIFIED"
THEOREM_RESOLUTION = "NOT_ASSESSED"


def canonical_bytes(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(value: object) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _required(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required")


def _sha(value: str, name: str) -> None:
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(f"{name} must be lowercase SHA-256")


@dataclass(frozen=True)
class DisagreementCase:
    case_id: str
    problem_id: str
    left_bundle_sha256: str
    right_bundle_sha256: str
    comparison_sha256: str
    field: str
    disagreement_type: str
    evidence_refs: tuple[str, ...]
    description: str
    case_sha256: str = ""

    def payload(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "case_sha256"}

    def sealed(self) -> "DisagreementCase":
        self.validate(require_seal=False)
        return DisagreementCase(**{**self.payload(), "case_sha256": digest(self.payload())})

    def validate(self, require_seal: bool = True) -> "DisagreementCase":
        for name in ("case_id", "problem_id", "field", "disagreement_type", "description"):
            _required(getattr(self, name), name)
        for name in ("left_bundle_sha256", "right_bundle_sha256", "comparison_sha256"):
            _sha(getattr(self, name), name)
        if self.left_bundle_sha256 == self.right_bundle_sha256:
            raise ValueError("disagreement case requires two distinct bundle digests")
        if not isinstance(self.evidence_refs, tuple) or any(
                not isinstance(x, str) or not x.strip() for x in self.evidence_refs):
            raise ValueError("evidence_refs must be a tuple of non-empty references")
        if require_seal:
            _sha(self.case_sha256, "case_sha256")
            if digest(self.payload()) != self.case_sha256:
                raise ValueError("case digest mismatch")
        return self


@dataclass(frozen=True)
class ReviewerCredential:
    reviewer_id: str
    organization_id: str
    role: str
    scope: str
    authority_id: str
    key_id: str
    qualification_status: str
    valid_from: str
    valid_until: str
    independence_declaration_ref: str
    conflict_declaration_ref: str

    def validate(self) -> "ReviewerCredential":
        for name in ("reviewer_id", "organization_id", "role", "scope", "authority_id",
                     "key_id", "qualification_status", "valid_from", "valid_until",
                     "independence_declaration_ref", "conflict_declaration_ref"):
            _required(getattr(self, name), name)
        if self.qualification_status != "QUALIFIED":
            raise ValueError("reviewer credential is not qualified")
        try:
            start = datetime.fromisoformat(self.valid_from.replace("Z", "+00:00"))
            end = datetime.fromisoformat(self.valid_until.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("credential validity timestamps must be ISO-8601") from exc
        if start.tzinfo is None or end.tzinfo is None or start >= end:
            raise ValueError("credential validity interval must be timezone-aware and ordered")
        return self


@dataclass(frozen=True)
class AdjudicationSubmission:
    case_sha256: str
    comparison_sha256: str
    left_bundle_sha256: str
    right_bundle_sha256: str
    reviewer_id: str
    organization_id: str
    decision: str
    rationale: str
    evidence_sha256: str
    timestamp: str
    nonce: str
    signature: str

    def validate(self) -> "AdjudicationSubmission":
        for name in ("reviewer_id", "organization_id", "rationale", "timestamp", "nonce", "signature"):
            _required(getattr(self, name), name)
        for name in ("case_sha256", "comparison_sha256", "left_bundle_sha256",
                     "right_bundle_sha256", "evidence_sha256"):
            _sha(getattr(self, name), name)
        if self.decision not in _DECISIONS:
            raise ValueError("unsupported adjudication decision")
        try:
            parsed = datetime.fromisoformat(self.timestamp.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("submission timestamp must be ISO-8601") from exc
        if parsed.tzinfo is None:
            raise ValueError("submission timestamp must include timezone")
        return self


@dataclass(frozen=True)
class AdjudicationReport:
    case_sha256: str
    comparison_sha256: str
    left_bundle_sha256: str
    right_bundle_sha256: str
    accepted_submissions: tuple[AdjudicationSubmission, ...]
    rejected_submissions: tuple[str, ...]
    dissenting_reviewer_ids: tuple[str, ...]
    organizations: tuple[str, ...]
    status: str
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    report_sha256: str


def _report_payload(report_fields: dict) -> dict:
    return {k: v for k, v in report_fields.items() if k != "report_sha256"}


def validate_report(report: AdjudicationReport) -> bool:
    if not isinstance(report, AdjudicationReport):
        raise ValueError("AdjudicationReport required")
    payload = asdict(report)
    expected = digest(_report_payload(payload))
    if expected != report.report_sha256:
        raise ValueError("adjudication report digest mismatch")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
            PROOF_VALIDITY, THEOREM_RESOLUTION, False):
        raise ValueError("adjudication cannot promote proof state")
    return True


def adjudicate_disagreement(
    case: DisagreementCase,
    submissions: Iterable[AdjudicationSubmission],
    credentials: dict[str, ReviewerCredential],
    *,
    signature_verifier: Callable[[AdjudicationSubmission, ReviewerCredential], bool] | None = None,
    reviewer_authorizer: Callable[[ReviewerCredential, DisagreementCase], bool] | None = None,
    conflict_checker: Callable[[ReviewerCredential, DisagreementCase], bool] | None = None,
    independence_verifier: Callable[[ReviewerCredential, ReviewerCredential, DisagreementCase], bool] | None = None,
    nonce_consumer: Callable[[str, str], bool] | None = None,
) -> AdjudicationReport:
    """Evaluate externally authenticated submissions; all trust callbacks are mandatory.

    conflict_checker returns True when a conflict EXISTS. independence_verifier
    returns True only when the two credentials are independently eligible.
    nonce_consumer(authority_id, nonce) must atomically return True exactly once
    for a fresh nonce, using the authority namespace of the reviewer credential.
    """
    case.validate()
    callbacks = (signature_verifier, reviewer_authorizer, conflict_checker,
                 independence_verifier, nonce_consumer)
    if any(not callable(cb) for cb in callbacks):
        raise ValueError("all external trust callbacks are required; adjudication fails closed")
    accepted: list[AdjudicationSubmission] = []
    rejected: list[str] = []
    seen_reviewers: set[str] = set()
    seen_nonces: set[str] = set()

    for index, submission in enumerate(submissions):
        label = f"submission[{index}]"
        try:
            submission.validate()
            if submission.case_sha256 != case.case_sha256:
                raise ValueError("case binding mismatch")
            if (submission.comparison_sha256, submission.left_bundle_sha256,
                    submission.right_bundle_sha256) != (
                    case.comparison_sha256, case.left_bundle_sha256, case.right_bundle_sha256):
                raise ValueError("comparison or bundle binding mismatch")
            if submission.reviewer_id in seen_reviewers:
                raise ValueError("duplicate reviewer submission")
            if submission.nonce in seen_nonces:
                raise ValueError("duplicate nonce in batch")
            credential = credentials.get(submission.reviewer_id)
            if credential is None:
                raise ValueError("reviewer credential missing")
            credential.validate()
            if (credential.reviewer_id, credential.organization_id) != (
                    submission.reviewer_id, submission.organization_id):
                raise ValueError("reviewer identity binding mismatch")
            if not reviewer_authorizer(credential, case):
                raise ValueError("reviewer not authorized for this case")
            if conflict_checker(credential, case):
                raise ValueError("reviewer conflict of interest")
            submitted_at = datetime.fromisoformat(submission.timestamp.replace("Z", "+00:00"))
            valid_from = datetime.fromisoformat(credential.valid_from.replace("Z", "+00:00"))
            valid_until = datetime.fromisoformat(credential.valid_until.replace("Z", "+00:00"))
            if not (valid_from <= submitted_at < valid_until):
                raise ValueError("reviewer credential was not valid at submission timestamp")
            if not signature_verifier(submission, credential):
                raise ValueError("signature verification failed")
            if not nonce_consumer(credential.authority_id, submission.nonce):
                raise ValueError("nonce replay or nonce service rejection")
            seen_reviewers.add(submission.reviewer_id)
            seen_nonces.add(submission.nonce)
            accepted.append(submission)
        except Exception as exc:
            rejected.append(f"{label}:{type(exc).__name__}:{exc}")

    # Independence is established by an external authority, never inferred from labels.
    independent_pair = False
    if len(accepted) >= 2:
        by_org: dict[str, list[AdjudicationSubmission]] = {}
        for item in accepted:
            by_org.setdefault(item.organization_id, []).append(item)
        for left in accepted:
            for right in accepted:
                if left.reviewer_id == right.reviewer_id or left.organization_id == right.organization_id:
                    continue
                lc, rc = credentials[left.reviewer_id], credentials[right.reviewer_id]
                if independence_verifier(lc, rc, case):
                    independent_pair = True
                    break
            if independent_pair:
                break

    decisions = {item.decision for item in accepted}
    if not accepted or not independent_pair:
        status = "AWAITING_REVIEW"
    elif "INCONCLUSIVE" in decisions:
        status = "INCONCLUSIVE"
    elif len(decisions) > 1:
        status = "DISPUTED"
    elif decisions == {"UPHELD"}:
        status = "CONSENSUS_UPHELD"
    elif decisions == {"DISMISSED"}:
        status = "CONSENSUS_DISMISSED"
    else:
        status = "AWAITING_REVIEW"

    # Keep all accepted decisions; dissent is never erased by a majority vote.
    dissent = tuple(sorted({s.reviewer_id for s in accepted
                            if len(decisions) > 1 or s.decision == "INCONCLUSIVE"}))
    fields = dict(
        case_sha256=case.case_sha256, comparison_sha256=case.comparison_sha256,
        left_bundle_sha256=case.left_bundle_sha256, right_bundle_sha256=case.right_bundle_sha256,
        accepted_submissions=tuple(accepted), rejected_submissions=tuple(rejected),
        dissenting_reviewer_ids=dissent,
        organizations=tuple(sorted({s.organization_id for s in accepted})),
        status=status, proof_validity=PROOF_VALIDITY,
        theorem_resolution=THEOREM_RESOLUTION, claim_state_mutated=False,
    )
    report = AdjudicationReport(**fields, report_sha256=digest(fields))
    validate_report(report)
    return report
