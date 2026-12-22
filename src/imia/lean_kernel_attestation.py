"""Authenticated, statement-bound Lean kernel-result attestations.

This module verifies HMAC-SHA256 attestations issued by a trusted runner.
Trust keys are supplied by the verifier and are never stored in the registry.
Authentication proves which shared-key holder made an assertion; it does not
independently prove that a genuine Lean kernel executed or that a theorem is true.
"""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import json
import re
from typing import Mapping

from .execution_evidence_registry import (
    ExecutionEvidenceEntry, ExecutionEvidenceRegistry, validate_execution_registry,
)
from .formal_statement_registry import FormalStatementVersion


KERNEL_OUTCOMES = frozenset({"KERNEL_ACCEPTED", "KERNEL_REJECTED", "KERNEL_ERROR"})


@dataclass(frozen=True)
class KernelAttestationPayload:
    attestation_id: str
    key_id: str
    runner_id: str
    runner_profile: str
    candidate_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    execution_result_sha256: str
    lean_version: str
    kernel_version: str
    kernel_binary_sha256: str
    project_manifest_sha256: str
    kernel_outcome: str
    kernel_returncode: int
    issued_at_utc: str
    nonce: str


@dataclass(frozen=True)
class SignedKernelAttestation:
    payload: KernelAttestationPayload
    signature_hmac_sha256: str


@dataclass(frozen=True)
class KernelAttestationAssessment:
    attestation_id: str
    status: str
    authenticated: bool
    kernel_outcome: str
    statement_id: str
    statement_version: int
    candidate_id: str
    execution_result_sha256: str
    reasons: tuple[str, ...]
    assessment_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class KernelAttestationRegistry:
    attestations: tuple[SignedKernelAttestation, ...] = ()


def _canonical_payload(payload: KernelAttestationPayload) -> bytes:
    return json.dumps(
        asdict(payload), sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    ).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    ).encode("utf-8")).hexdigest()


def _valid_sha256(value: str) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _validate_payload(payload: KernelAttestationPayload) -> None:
    if not isinstance(payload, KernelAttestationPayload):
        raise ValueError("KernelAttestationPayload required")
    for name in (
        "attestation_id", "key_id", "runner_id", "runner_profile",
        "candidate_id", "problem_id", "statement_id", "lean_version",
        "kernel_version", "issued_at_utc", "nonce",
    ):
        value = getattr(payload, name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(name + " is required")
    if isinstance(payload.statement_version, bool) or not isinstance(payload.statement_version, int) or payload.statement_version < 1:
        raise ValueError("statement_version must be a positive integer")
    if isinstance(payload.kernel_returncode, bool) or not isinstance(payload.kernel_returncode, int):
        raise ValueError("kernel_returncode must be an integer")
    if payload.kernel_outcome not in KERNEL_OUTCOMES:
        raise ValueError("unsupported kernel outcome")
    for name in (
        "statement_sha256", "source_sha256", "execution_result_sha256",
        "kernel_binary_sha256", "project_manifest_sha256",
    ):
        if not _valid_sha256(getattr(payload, name)):
            raise ValueError(name + " must be lowercase SHA-256")
    try:
        issued = datetime.fromisoformat(payload.issued_at_utc.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError("issued_at_utc must be an ISO-8601 timestamp") from exc
    if issued.tzinfo is None or issued.utcoffset() != timezone.utc.utcoffset(issued):
        raise ValueError("issued_at_utc must include a UTC timezone")


def sign_kernel_attestation(
    payload: KernelAttestationPayload, shared_secret: bytes,
) -> SignedKernelAttestation:
    """Create an HMAC signature in the trusted runner; never embed secrets."""
    _validate_payload(payload)
    if not isinstance(shared_secret, bytes) or len(shared_secret) < 32:
        raise ValueError("shared_secret must contain at least 32 bytes")
    signature = hmac.new(shared_secret, _canonical_payload(payload), hashlib.sha256).hexdigest()
    return SignedKernelAttestation(payload, signature)


def assess_kernel_attestation(
    attestation: SignedKernelAttestation,
    *,
    statement: FormalStatementVersion,
    execution_entry: ExecutionEvidenceEntry,
    trusted_keys: Mapping[str, bytes],
) -> KernelAttestationAssessment:
    """Authenticate and bind a runner assertion to exact statement/execution data."""
    if not isinstance(attestation, SignedKernelAttestation):
        raise ValueError("SignedKernelAttestation required")
    payload = attestation.payload
    _validate_payload(payload)
    if not isinstance(statement, FormalStatementVersion):
        raise ValueError("FormalStatementVersion required")
    statement.validate()
    if not isinstance(execution_entry, ExecutionEvidenceEntry):
        raise ValueError("ExecutionEvidenceEntry required")
    validate_execution_registry(ExecutionEvidenceRegistry((execution_entry,)))

    reasons = []
    key = trusted_keys.get(payload.key_id) if isinstance(trusted_keys, Mapping) else None
    authenticated = False
    if not isinstance(key, bytes) or len(key) < 32:
        reasons.append("No trusted shared key is configured for this key_id.")
    elif not isinstance(attestation.signature_hmac_sha256, str) or not re.fullmatch(
        r"[0-9a-f]{64}", attestation.signature_hmac_sha256
    ):
        reasons.append("Signature encoding is invalid.")
    else:
        expected = hmac.new(key, _canonical_payload(payload), hashlib.sha256).hexdigest()
        authenticated = hmac.compare_digest(expected, attestation.signature_hmac_sha256)
        if not authenticated:
            reasons.append("HMAC signature verification failed.")

    binding = execution_entry.binding
    execution = execution_entry.execution
    exact = {
        "runner_id": execution.runner_id,
        "runner_profile": execution.runner_profile,
        "candidate_id": binding.candidate_id,
        "problem_id": statement.problem_id,
        "statement_id": statement.statement_id,
        "statement_version": statement.version,
        "statement_sha256": statement.statement_text_sha256,
        "source_sha256": statement.source_sha256,
        "execution_result_sha256": execution.result_sha256,
        "lean_version": execution.lean_version,
    }
    mismatches = [name for name, expected_value in exact.items()
                  if getattr(payload, name) != expected_value]
    if execution.status != "EXECUTED" or execution.returncode != 0:
        mismatches.append("execution_status")
    if binding.statement != statement.statement_text:
        mismatches.append("execution_statement_text")
    if execution.proof_validity != "NOT_VERIFIED":
        mismatches.append("execution_proof_validity")
    if mismatches:
        reasons.append("Attestation does not match exact registered execution fields: "
                       + ", ".join(sorted(set(mismatches))) + ".")

    if not authenticated:
        status = "UNAUTHENTICATED"
    elif mismatches:
        status = "BINDING_MISMATCH"
    elif payload.kernel_outcome == "KERNEL_ACCEPTED" and payload.kernel_returncode == 0:
        status = "AUTHENTICATED_KERNEL_ACCEPTED"
    elif payload.kernel_outcome == "KERNEL_REJECTED":
        status = "AUTHENTICATED_KERNEL_REJECTED"
    else:
        status = "AUTHENTICATED_KERNEL_ERROR"

    assessment_payload = {
        "attestation_id": payload.attestation_id,
        "status": status,
        "authenticated": authenticated,
        "kernel_outcome": payload.kernel_outcome,
        "statement_id": statement.statement_id,
        "statement_version": statement.version,
        "candidate_id": binding.candidate_id,
        "execution_result_sha256": execution.result_sha256,
        "reasons": reasons,
        "proof_validity": "NOT_VERIFIED",
        "claim_state_mutated": False,
    }
    return KernelAttestationAssessment(
        attestation_id=payload.attestation_id, status=status,
        authenticated=authenticated, kernel_outcome=payload.kernel_outcome,
        statement_id=statement.statement_id, statement_version=statement.version,
        candidate_id=binding.candidate_id,
        execution_result_sha256=execution.result_sha256,
        reasons=tuple(reasons), assessment_sha256=_digest(assessment_payload),
    )


def append_kernel_attestation(
    registry: KernelAttestationRegistry,
    attestation: SignedKernelAttestation,
    assessment: KernelAttestationAssessment,
) -> KernelAttestationRegistry:
    """Append only authenticated, correctly bound assertions; reject replay."""
    validate_kernel_attestation_registry(registry)
    if not isinstance(attestation, SignedKernelAttestation):
        raise ValueError("SignedKernelAttestation required")
    if not isinstance(assessment, KernelAttestationAssessment):
        raise ValueError("KernelAttestationAssessment required")
    if not assessment.authenticated or assessment.status in {
        "UNAUTHENTICATED", "BINDING_MISMATCH",
    }:
        raise ValueError("only authenticated, correctly bound attestations may be registered")
    if assessment.attestation_id != attestation.payload.attestation_id:
        raise ValueError("assessment/attestation identity mismatch")
    existing_ids = {x.payload.attestation_id for x in registry.attestations}
    existing_nonces = {x.payload.nonce for x in registry.attestations}
    if attestation.payload.attestation_id in existing_ids:
        raise ValueError("duplicate attestation_id")
    if attestation.payload.nonce in existing_nonces:
        raise ValueError("replayed attestation nonce")
    updated = KernelAttestationRegistry(registry.attestations + (attestation,))
    validate_kernel_attestation_registry(updated)
    return updated


def validate_kernel_attestation_registry(registry: KernelAttestationRegistry) -> None:
    if not isinstance(registry, KernelAttestationRegistry):
        raise ValueError("KernelAttestationRegistry required")
    ids, nonces = set(), set()
    for attestation in registry.attestations:
        if not isinstance(attestation, SignedKernelAttestation):
            raise ValueError("registry entries must be signed attestations")
        _validate_payload(attestation.payload)
        if not re.fullmatch(r"[0-9a-f]{64}", attestation.signature_hmac_sha256 or ""):
            raise ValueError("invalid attestation signature encoding")
        if attestation.payload.attestation_id in ids:
            raise ValueError("duplicate attestation_id")
        if attestation.payload.nonce in nonces:
            raise ValueError("replayed attestation nonce")
        ids.add(attestation.payload.attestation_id)
        nonces.add(attestation.payload.nonce)
