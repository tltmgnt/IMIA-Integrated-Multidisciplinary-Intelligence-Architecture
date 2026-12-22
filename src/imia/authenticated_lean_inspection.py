"""Authenticated provenance envelopes for Lean-native inspection reports.

This module verifies signed, request-bound inspection records. It does not
launch Lean, inspect host processes, or prove that a signer actually ran Lean.
HMAC establishes possession of a configured shared secret only.
"""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone, timedelta
import hashlib
import hmac
import json
import re
from typing import Mapping

from .lean_native_semantic_verification import (
    LeanNativeInspection, LeanSemanticPolicy, assess_lean_native_inspection,
)

_SHA = re.compile(r"^[0-9a-f]{64}$")


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _sha(value, name):
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _utc(value, name):
    _required(value, name)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(name + " must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        raise ValueError(name + " must be UTC and timezone-aware")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class LeanInspectionRequest:
    inspection_id: str
    nonce: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    project_manifest_sha256: str
    kernel_binary_sha256: str
    lean_version: str
    kernel_version: str
    invocation_sha256: str
    policy_sha256: str
    requested_at_utc: str

    def validate(self):
        for name in ("inspection_id", "nonce", "problem_id", "statement_id",
                     "lean_version", "kernel_version"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        for name in ("statement_sha256", "source_sha256", "project_manifest_sha256",
                     "kernel_binary_sha256", "invocation_sha256", "policy_sha256"):
            _sha(getattr(self, name), name)
        _utc(self.requested_at_utc, "requested_at_utc")


@dataclass(frozen=True)
class LeanInspectionEnvelope:
    schema: str
    inspection_id: str
    nonce: str
    request_sha256: str
    policy_sha256: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    project_manifest_sha256: str
    kernel_binary_sha256: str
    lean_version: str
    kernel_version: str
    invocation_sha256: str
    adapter_id: str
    runner_id: str
    environment_sha256: str
    started_at_utc: str
    completed_at_utc: str
    exit_code: int
    report_sha256: str
    stdout_sha256: str
    stderr_sha256: str
    key_id: str
    signature_hmac_sha256: str

    def unsigned_payload(self):
        return {k: v for k, v in asdict(self).items()
                if k != "signature_hmac_sha256"}

    def validate(self):
        if self.schema != "imia.authenticated-lean-inspection-envelope.v1":
            raise ValueError("unsupported envelope schema")
        for name in ("inspection_id", "nonce", "adapter_id", "runner_id", "key_id"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        if isinstance(self.exit_code, bool) or not isinstance(self.exit_code, int):
            raise ValueError("exit_code must be an integer")
        for name in ("request_sha256", "policy_sha256", "statement_sha256",
                     "source_sha256", "project_manifest_sha256", "kernel_binary_sha256",
                     "invocation_sha256", "environment_sha256", "report_sha256",
                     "stdout_sha256", "stderr_sha256", "signature_hmac_sha256"):
            _sha(getattr(self, name), name)
        started = _utc(self.started_at_utc, "started_at_utc")
        completed = _utc(self.completed_at_utc, "completed_at_utc")
        if completed < started:
            raise ValueError("inspection completion precedes start")


@dataclass(frozen=True)
class AuthenticatedInspectionAssessment:
    inspection_id: str
    status: str
    authenticated: bool
    request_sha256: str
    report_sha256: str
    semantic_status: str
    blockers: tuple[str, ...]
    assessment_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class InspectionEvidenceRegistry:
    envelopes: tuple[LeanInspectionEnvelope, ...] = ()


def build_inspection_request(policy: LeanSemanticPolicy, *, inspection_id: str,
                             nonce: str, invocation_sha256: str,
                             requested_at_utc: str) -> LeanInspectionRequest:
    policy.validate()
    policy_payload = asdict(policy)
    request = LeanInspectionRequest(
        inspection_id=inspection_id, nonce=nonce, problem_id=policy.problem_id,
        statement_id=policy.statement_id, statement_version=policy.statement_version,
        statement_sha256=policy.statement_sha256,
        source_sha256=policy.expected_source_sha256,
        project_manifest_sha256=policy.expected_project_manifest_sha256,
        kernel_binary_sha256=policy.expected_kernel_binary_sha256,
        lean_version=policy.expected_lean_version,
        kernel_version=policy.expected_kernel_version,
        invocation_sha256=invocation_sha256, policy_sha256=_digest(policy_payload),
        requested_at_utc=requested_at_utc,
    )
    request.validate()
    return request


def request_digest(request: LeanInspectionRequest) -> str:
    request.validate()
    return _digest(asdict(request))


def sign_inspection_envelope(fields: dict, shared_secret: bytes) -> LeanInspectionEnvelope:
    """Sign adapter-produced envelope fields in the trusted runner boundary."""
    if not isinstance(shared_secret, bytes) or len(shared_secret) < 32:
        raise ValueError("shared_secret must contain at least 32 bytes")
    payload = dict(fields)
    payload["schema"] = "imia.authenticated-lean-inspection-envelope.v1"
    payload["signature_hmac_sha256"] = "0" * 64
    provisional = LeanInspectionEnvelope(**payload)
    provisional.validate()
    signature = hmac.new(shared_secret, _canonical(provisional.unsigned_payload()),
                         hashlib.sha256).hexdigest()
    signed = LeanInspectionEnvelope(**{**payload, "signature_hmac_sha256": signature})
    signed.validate()
    return signed


def assess_authenticated_inspection(request: LeanInspectionRequest,
                                    envelope: LeanInspectionEnvelope,
                                    report: LeanNativeInspection,
                                    policy: LeanSemanticPolicy,
                                    *, trusted_keys: Mapping[str, bytes],
                                    now_utc: str,
                                    max_age_seconds: int = 86400,
                                    future_skew_seconds: int = 60) -> AuthenticatedInspectionAssessment:
    request.validate()
    envelope.validate()
    report.validate()
    policy.validate()
    if isinstance(max_age_seconds, bool) or not isinstance(max_age_seconds, int) or max_age_seconds < 1:
        raise ValueError("max_age_seconds must be positive")
    if isinstance(future_skew_seconds, bool) or not isinstance(future_skew_seconds, int) or future_skew_seconds < 0:
        raise ValueError("future_skew_seconds must be non-negative")
    now = _utc(now_utc, "now_utc")
    started = _utc(envelope.started_at_utc, "started_at_utc")
    completed = _utc(envelope.completed_at_utc, "completed_at_utc")
    blockers = []
    key = trusted_keys.get(envelope.key_id) if isinstance(trusted_keys, Mapping) else None
    authenticated = False
    if not isinstance(key, bytes) or len(key) < 32:
        blockers.append("TRUSTED_KEY_UNAVAILABLE")
    else:
        expected = hmac.new(key, _canonical(envelope.unsigned_payload()),
                            hashlib.sha256).hexdigest()
        authenticated = hmac.compare_digest(expected, envelope.signature_hmac_sha256)
        if not authenticated:
            blockers.append("HMAC_VERIFICATION_FAILED")

    expected_request_digest = request_digest(request)
    if envelope.request_sha256 != expected_request_digest:
        blockers.append("REQUEST_DIGEST_MISMATCH")
    exact = {
        "inspection_id": request.inspection_id, "nonce": request.nonce,
        "problem_id": request.problem_id, "statement_id": request.statement_id,
        "statement_version": request.statement_version,
        "statement_sha256": request.statement_sha256,
        "source_sha256": request.source_sha256,
        "project_manifest_sha256": request.project_manifest_sha256,
        "kernel_binary_sha256": request.kernel_binary_sha256,
        "lean_version": request.lean_version, "kernel_version": request.kernel_version,
        "invocation_sha256": request.invocation_sha256,
        "policy_sha256": request.policy_sha256,
    }
    for field, expected_value in exact.items():
        if getattr(envelope, field) != expected_value:
            blockers.append("REQUEST_BINDING_MISMATCH:" + field)
    if report.report_sha256 != envelope.report_sha256:
        blockers.append("REPORT_DIGEST_MISMATCH")
    if (report.inspection_id, report.problem_id, report.statement_id,
        report.statement_version, report.statement_sha256, report.source_sha256,
        report.project_manifest_sha256, report.kernel_binary_sha256,
        report.lean_version, report.kernel_version, report.runner_id) != (
        request.inspection_id, request.problem_id, request.statement_id,
        request.statement_version, request.statement_sha256, request.source_sha256,
        request.project_manifest_sha256, request.kernel_binary_sha256,
        request.lean_version, request.kernel_version, envelope.runner_id):
        blockers.append("NATIVE_REPORT_BINDING_MISMATCH")
    requested = _utc(request.requested_at_utc, "requested_at_utc")
    if started < requested - timedelta(seconds=future_skew_seconds):
        blockers.append("EXECUTION_PRECEDES_REQUEST")
    if started > now + timedelta(seconds=future_skew_seconds) or completed > now + timedelta(seconds=future_skew_seconds):
        blockers.append("EXECUTION_TIMESTAMP_IN_FUTURE")
    if (now - completed).total_seconds() > max_age_seconds:
        blockers.append("INSPECTION_ENVELOPE_EXPIRED")
    if envelope.exit_code != 0 or report.exit_code != 0:
        blockers.append("INSPECTION_EXIT_NONZERO")
    semantic = assess_lean_native_inspection(policy, report)
    if semantic.status != "LEAN_SEMANTIC_REPORT_CONFORMANT_REQUIRES_EXTERNAL_REVIEW":
        blockers.append("LEAN_SEMANTIC_POLICY_BLOCKED")
    if not authenticated:
        status = "UNAUTHENTICATED"
    elif blockers:
        status = "AUTHENTICATED_INSPECTION_BLOCKED"
    else:
        status = "AUTHENTICATED_INSPECTION_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_REVIEW"
    payload = {
        "inspection_id": request.inspection_id, "status": status,
        "authenticated": authenticated, "request_sha256": expected_request_digest,
        "report_sha256": report.report_sha256, "semantic_status": semantic.status,
        "blockers": tuple(sorted(set(blockers))), "proof_validity": "NOT_VERIFIED",
        "theorem_resolution": "NOT_ASSESSED", "claim_state_mutated": False,
    }
    return AuthenticatedInspectionAssessment(
        request.inspection_id, status, authenticated, expected_request_digest,
        report.report_sha256, semantic.status, payload["blockers"], _digest(payload),
    )


def append_inspection_evidence(registry: InspectionEvidenceRegistry,
                               envelope: LeanInspectionEnvelope,
                               assessment: AuthenticatedInspectionAssessment) -> InspectionEvidenceRegistry:
    if not isinstance(registry, InspectionEvidenceRegistry):
        raise ValueError("InspectionEvidenceRegistry required")
    if assessment.status != "AUTHENTICATED_INSPECTION_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_REVIEW":
        raise ValueError("only conformant authenticated inspections may be recorded")
    ids = {x.inspection_id for x in registry.envelopes}
    nonces = {x.nonce for x in registry.envelopes}
    if envelope.inspection_id in ids:
        raise ValueError("duplicate inspection_id")
    if envelope.nonce in nonces:
        raise ValueError("replayed inspection nonce")
    updated = InspectionEvidenceRegistry(registry.envelopes + (envelope,))
    validate_inspection_registry(updated)
    return updated


def validate_inspection_registry(registry: InspectionEvidenceRegistry):
    if not isinstance(registry, InspectionEvidenceRegistry):
        raise ValueError("InspectionEvidenceRegistry required")
    ids, nonces = set(), set()
    for envelope in registry.envelopes:
        envelope.validate()
        if envelope.inspection_id in ids:
            raise ValueError("duplicate inspection_id")
        if envelope.nonce in nonces:
            raise ValueError("replayed inspection nonce")
        ids.add(envelope.inspection_id)
        nonces.add(envelope.nonce)


def validate_inspection_assessment(assessment: AuthenticatedInspectionAssessment):
    if not isinstance(assessment, AuthenticatedInspectionAssessment):
        raise ValueError("AuthenticatedInspectionAssessment required")
    if (assessment.proof_validity, assessment.theorem_resolution,
        assessment.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("inspection provenance cannot promote theorem state")
    payload = {
        "inspection_id": assessment.inspection_id, "status": assessment.status,
        "authenticated": assessment.authenticated,
        "request_sha256": assessment.request_sha256,
        "report_sha256": assessment.report_sha256,
        "semantic_status": assessment.semantic_status,
        "blockers": assessment.blockers, "proof_validity": assessment.proof_validity,
        "theorem_resolution": assessment.theorem_resolution,
        "claim_state_mutated": assessment.claim_state_mutated,
    }
    if _digest(payload) != assessment.assessment_sha256:
        raise ValueError("inspection assessment digest mismatch")
