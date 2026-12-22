"""Evidence-to-theorem binding and external reviewer gate (Milestone 200).

This module verifies exact artifact bindings and the structure of reviewer
attestations. Semantic equivalence between a formal declaration and the
intended Millennium statement remains a human mathematical judgment. A
trusted public-key verifier and identity/qualification registry are external
prerequisites; this module does not implement or simulate them.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Callable, Iterable

from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS

_SHA = re.compile(r"^[0-9a-f]{64}$")
_REQUIRED_BINDINGS = (
    "statement_sha256", "theorem_declaration_sha256", "lean_source_sha256",
    "proof_artifact_sha256", "project_sha256", "toolchain_sha256",
    "environment_sha256", "replay_report_sha256", "prior_dossier_sha256",
)
_DECISIONS = frozenset({"ACCEPT", "REJECT", "INCONCLUSIVE"})


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value, name):
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")


@dataclass(frozen=True)
class TheoremEvidenceBinding:
    problem_id: str
    statement_id: str
    statement_version: int
    candidate_id: str
    theorem_name: str
    bindings: tuple[tuple[str, str], ...]

    def validate(self):
        if self.problem_id not in OPEN_PROBLEM_IDS:
            raise ValueError("unknown or non-open Millennium problem")
        for name in ("statement_id", "candidate_id", "theorem_name"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be a positive integer")
        if not isinstance(self.bindings, tuple):
            raise ValueError("bindings must be an immutable tuple")
        keys = tuple(k for k, _ in self.bindings)
        if keys != _REQUIRED_BINDINGS:
            raise ValueError("bindings must contain the exact required digest keys in canonical order")
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate binding key")
        for key, value in self.bindings:
            _sha(value, key)

    def as_mapping(self):
        self.validate()
        return dict(self.bindings)

    @property
    def binding_sha256(self):
        return _digest(asdict(self))


@dataclass(frozen=True)
class ExternalReviewerAttestation:
    reviewer_id: str
    organization_id: str
    role: str
    qualification_evidence_ref: str
    review_scope: str
    conflict_declaration: str
    issued_at_utc: str
    expires_at_utc: str
    decision: str
    findings: tuple[str, ...]
    binding_sha256: str
    nonce: str
    key_id: str
    trust_policy_ref: str
    signature: str

    def unsigned_payload(self):
        return {k: v for k, v in asdict(self).items() if k != "signature"}

    def validate_shape(self):
        for name in ("reviewer_id", "organization_id", "role",
                     "qualification_evidence_ref", "review_scope",
                     "conflict_declaration", "issued_at_utc", "expires_at_utc",
                     "nonce", "key_id", "trust_policy_ref", "signature"):
            _required(getattr(self, name), name)
        if self.decision not in _DECISIONS:
            raise ValueError("unsupported review decision")
        if not isinstance(self.findings, tuple) or any(not isinstance(x, str) or not x.strip() for x in self.findings):
            raise ValueError("findings must be a tuple of non-empty strings")
        if self.decision == "ACCEPT" and self.findings:
            raise ValueError("acceptance cannot contain unresolved findings")
        if self.decision != "ACCEPT" and not self.findings:
            raise ValueError("rejection or inconclusive review requires findings")
        _sha(self.binding_sha256, "binding_sha256")


@dataclass(frozen=True)
class ReviewerAssessment:
    reviewer_id: str
    organization_id: str
    decision: str
    signature_verified: bool
    binding_exact: bool
    blockers: tuple[str, ...]


@dataclass(frozen=True)
class ProblemEquivalenceAssessment:
    problem_id: str
    status: str
    binding_sha256: str
    reviewer_count: int
    organization_count: int
    accepted_reviewer_count: int
    findings: tuple[str, ...]
    disposition: str


@dataclass(frozen=True)
class EvidenceTheoremEquivalenceReport:
    audit_id: str
    assessments: tuple[ProblemEquivalenceAssessment, ...]
    expected_problem_ids: tuple[str, ...]
    covered_problem_ids: tuple[str, ...]
    ready_for_human_semantic_review_count: int
    blocked_count: int
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def assess_problem_binding(
    binding: TheoremEvidenceBinding,
    attestations: Iterable[ExternalReviewerAttestation],
    *,
    trusted_signature_verifier: Callable[[str, bytes, str], bool] | None = None,
    required_reviewers: int = 2,
) -> ProblemEquivalenceAssessment:
    """Check exact digest bindings and reviewer signatures via an injected trust service.

    The verifier contract is (key_id, canonical_unsigned_payload_bytes,
    signature) -> bool. Its identity/qualification trust roots are external.
    """
    binding.validate()
    if isinstance(required_reviewers, bool) or not isinstance(required_reviewers, int) or required_reviewers < 2:
        raise ValueError("required_reviewers must be at least two")
    rows = tuple(attestations)
    seen_ids, seen_nonces = set(), set()
    assessed = []
    expected_digest = binding.binding_sha256
    for item in rows:
        if not isinstance(item, ExternalReviewerAttestation):
            raise ValueError("reviewer attestation record required")
        item.validate_shape()
        if item.reviewer_id in seen_ids:
            raise ValueError("duplicate reviewer identity")
        if item.nonce in seen_nonces:
            raise ValueError("duplicate reviewer nonce / replay")
        seen_ids.add(item.reviewer_id)
        seen_nonces.add(item.nonce)
        exact = item.binding_sha256 == expected_digest
        verified = False
        blockers = []
        if not exact:
            blockers.append("REVIEWER_ATTESTATION_BINDING_MISMATCH")
        if trusted_signature_verifier is None:
            blockers.append("TRUSTED_PUBLIC_KEY_SIGNATURE_VERIFIER_NOT_CONFIGURED")
        else:
            try:
                verified = bool(trusted_signature_verifier(
                    item.key_id, _canonical(item.unsigned_payload()), item.signature
                ))
            except Exception:
                verified = False
            if not verified:
                blockers.append("REVIEWER_SIGNATURE_NOT_VERIFIED")
        if item.decision != "ACCEPT":
            blockers.append("REVIEWER_DID_NOT_ACCEPT")
        assessed.append(ReviewerAssessment(
            item.reviewer_id, item.organization_id, item.decision,
            verified, exact, tuple(blockers)
        ))
    organizations = {x.organization_id for x in rows}
    accepted = sum(x.decision == "ACCEPT" and x.signature_verified and x.binding_exact
                   and not x.blockers for x in assessed)
    findings = []
    if len(rows) < required_reviewers:
        findings.append("INSUFFICIENT_REVIEWER_COUNT")
    if len(organizations) < required_reviewers:
        findings.append("INSUFFICIENT_DISTINCT_ORGANIZATIONS")
    if accepted < required_reviewers:
        findings.append("INSUFFICIENT_VERIFIED_ACCEPTING_ATTESTATIONS")
    if trusted_signature_verifier is None:
        findings.append("EXTERNAL_TRUST_SERVICE_REQUIRED")
    # Even valid signatures cannot prove that a theorem declaration is
    # semantically equivalent to the intended natural-language statement.
    findings.append("HUMAN_SEMANTIC_EQUIVALENCE_REVIEW_REQUIRED")
    status = ("EVIDENCE_BINDING_CONSISTENT_REQUIRES_HUMAN_SEMANTIC_REVIEW"
              if not any(x in findings for x in (
                  "INSUFFICIENT_REVIEWER_COUNT", "INSUFFICIENT_DISTINCT_ORGANIZATIONS",
                  "INSUFFICIENT_VERIFIED_ACCEPTING_ATTESTATIONS", "EXTERNAL_TRUST_SERVICE_REQUIRED"))
              else "BLOCKED_PENDING_TRUSTED_EXTERNAL_REVIEW")
    return ProblemEquivalenceAssessment(
        binding.problem_id, status, expected_digest, len(rows),
        len(organizations), accepted, tuple(findings),
        "NO_PROOF_PROMOTION; HUMAN SEMANTIC REVIEW AND EXTERNAL CERTIFICATION REQUIRED"
    )


def evaluate_six_problem_equivalence(
    audit_id: str,
    bindings: Iterable[TheoremEvidenceBinding],
    attestations_by_problem: dict[str, Iterable[ExternalReviewerAttestation]],
    *,
    trusted_signature_verifier: Callable[[str, bytes, str], bool] | None = None,
    required_reviewers: int = 2,
) -> EvidenceTheoremEquivalenceReport:
    _required(audit_id, "audit_id")
    rows = tuple(bindings)
    by_problem = {}
    for binding in rows:
        binding.validate()
        if binding.problem_id in by_problem:
            raise ValueError("duplicate problem binding")
        by_problem[binding.problem_id] = binding
    if tuple(by_problem) != OPEN_PROBLEM_IDS:
        raise ValueError("exactly six canonical problem bindings in canonical order are required")
    if set(attestations_by_problem) != set(OPEN_PROBLEM_IDS):
        raise ValueError("attestations_by_problem must cover exactly the six open problems")
    assessments = tuple(assess_problem_binding(
        by_problem[problem], attestations_by_problem[problem],
        trusted_signature_verifier=trusted_signature_verifier,
        required_reviewers=required_reviewers,
    ) for problem in OPEN_PROBLEM_IDS)
    ready = sum(x.status == "EVIDENCE_BINDING_CONSISTENT_REQUIRES_HUMAN_SEMANTIC_REVIEW"
                for x in assessments)
    blocked = 6 - ready
    decision = ("SIX_PROBLEM_BINDINGS_CONSISTENT_HUMAN_SEMANTIC_REVIEW_REQUIRED"
                if blocked == 0 else "SIX_PROBLEM_EXTERNAL_REVIEW_AUTHENTICATION_INCOMPLETE")
    payload = {
        "audit_id": audit_id, "assessments": [asdict(x) for x in assessments],
        "expected_problem_ids": OPEN_PROBLEM_IDS, "covered_problem_ids": OPEN_PROBLEM_IDS,
        "ready_for_human_semantic_review_count": ready, "blocked_count": blocked,
        "decision": decision, "proof_validity": "NOT_VERIFIED",
        "theorem_resolution": "NOT_ASSESSED", "claim_state_mutated": False,
    }
    report = EvidenceTheoremEquivalenceReport(
        audit_id, assessments, OPEN_PROBLEM_IDS, OPEN_PROBLEM_IDS,
        ready, blocked, decision, _digest(payload)
    )
    validate_evidence_theorem_equivalence_report(report)
    return report


def validate_evidence_theorem_equivalence_report(report):
    if not isinstance(report, EvidenceTheoremEquivalenceReport):
        raise ValueError("EvidenceTheoremEquivalenceReport required")
    if report.expected_problem_ids != OPEN_PROBLEM_IDS or report.covered_problem_ids != OPEN_PROBLEM_IDS:
        raise ValueError("canonical six-problem coverage mismatch")
    if tuple(x.problem_id for x in report.assessments) != OPEN_PROBLEM_IDS:
        raise ValueError("assessment order/coverage mismatch")
    ready = sum(x.status == "EVIDENCE_BINDING_CONSISTENT_REQUIRES_HUMAN_SEMANTIC_REVIEW"
                for x in report.assessments)
    if report.ready_for_human_semantic_review_count != ready or report.blocked_count != 6-ready:
        raise ValueError("assessment counts do not reconcile")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False
    ):
        raise ValueError("equivalence gate cannot promote theorem proof state")
    decision = ("SIX_PROBLEM_BINDINGS_CONSISTENT_HUMAN_SEMANTIC_REVIEW_REQUIRED"
                if report.blocked_count == 0 else
                "SIX_PROBLEM_EXTERNAL_REVIEW_AUTHENTICATION_INCOMPLETE")
    if report.decision != decision:
        raise ValueError("portfolio decision conflicts with assessments")
    payload = {
        "audit_id": report.audit_id, "assessments": [asdict(x) for x in report.assessments],
        "expected_problem_ids": report.expected_problem_ids,
        "covered_problem_ids": report.covered_problem_ids,
        "ready_for_human_semantic_review_count": report.ready_for_human_semantic_review_count,
        "blocked_count": report.blocked_count, "decision": report.decision,
        "proof_validity": report.proof_validity,
        "theorem_resolution": report.theorem_resolution,
        "claim_state_mutated": report.claim_state_mutated,
    }
    if _digest(payload) != report.report_sha256:
        raise ValueError("report digest mismatch")
    return True
