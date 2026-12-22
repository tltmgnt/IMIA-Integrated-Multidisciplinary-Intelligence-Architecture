"""Reproducible proof-certificate manifest over existing verification evidence.

A certificate binds exact artifact bytes to candidate execution and independent
checker attestations. It is not a proof kernel or acceptance decision.
"""
from dataclasses import dataclass
import hashlib
import json
from typing import Iterable

from .execution_evidence_registry import ExecutionEvidenceRegistry, validate_execution_registry
from .independent_proof_verification import (
    VerificationAttestation, assess_independent_verification, _validate_attestation,
)


@dataclass(frozen=True)
class ProofCertificate:
    certificate_id: str
    schema_version: str
    candidate_id: str
    problem_id: str
    claim_id: str
    theorem_name: str
    theorem_statement: str
    statement_sha256: str
    artifact_sha256: str
    source_sha256: str
    execution_result_sha256: str
    runner_id: str
    runner_profile: str
    lean_version: str
    checker_attestation_ids: tuple[str, ...]
    checker_attestation_digests: tuple[str, ...]
    verification_policy: str
    verification_status: str
    proof_validity: str
    result_sha256: str


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _payload(certificate: ProofCertificate) -> dict[str, object]:
    return {
        "certificate_id": certificate.certificate_id,
        "schema_version": certificate.schema_version,
        "candidate_id": certificate.candidate_id,
        "problem_id": certificate.problem_id,
        "claim_id": certificate.claim_id,
        "theorem_name": certificate.theorem_name,
        "theorem_statement": certificate.theorem_statement,
        "statement_sha256": certificate.statement_sha256,
        "artifact_sha256": certificate.artifact_sha256,
        "source_sha256": certificate.source_sha256,
        "execution_result_sha256": certificate.execution_result_sha256,
        "runner_id": certificate.runner_id,
        "runner_profile": certificate.runner_profile,
        "lean_version": certificate.lean_version,
        "checker_attestation_ids": list(certificate.checker_attestation_ids),
        "checker_attestation_digests": list(certificate.checker_attestation_digests),
        "verification_policy": certificate.verification_policy,
        "verification_status": certificate.verification_status,
        "proof_validity": certificate.proof_validity,
    }


def create_proof_certificate(
    registry: ExecutionEvidenceRegistry,
    candidate_id: str,
    theorem_name: str,
    theorem_statement: str,
    artifact: bytes,
    attestations: Iterable[VerificationAttestation],
    allowed_axioms: Iterable[str] = (),
    minimum_independent_verifiers: int = 2,
) -> ProofCertificate:
    """Create a manifest only when current evidence assesses VERIFIED."""
    validate_execution_registry(registry)
    if not isinstance(artifact, bytes) or not artifact:
        raise ValueError("artifact must be non-empty bytes")
    if not isinstance(theorem_statement, str) or not theorem_statement.strip():
        raise ValueError("theorem_statement is required")
    artifact_digest = _sha256(artifact)
    entries = [
        entry for entry in registry.entries
        if entry.binding.candidate_id == candidate_id
        and entry.execution.status == "EXECUTED"
    ]
    if not entries:
        raise ValueError("candidate has no successful execution evidence")
    entry = entries[-1]
    execution = entry.execution
    if artifact_digest != execution.source_sha256:
        raise ValueError("artifact digest does not match registered execution source")
    if theorem_statement != entry.binding.statement:
        raise ValueError("theorem statement does not match registered candidate binding")
    statement_digest = _sha256(theorem_statement.encode("utf-8"))
    if statement_digest != execution.statement_sha256:
        raise ValueError("theorem statement digest does not match execution")
    items = tuple(attestations)
    for item in items:
        _validate_attestation(item)
    assessment = assess_independent_verification(
        registry, candidate_id, theorem_name, items,
        allowed_axioms=allowed_axioms,
        minimum_independent_verifiers=minimum_independent_verifiers,
    )
    if assessment.status != "VERIFIED":
        raise ValueError("certificate creation blocked: " + assessment.status)
    accepted = [
        item for item in items
        if item.attestation_id in assessment.accepted_attestation_ids
    ]
    if not execution.runner_id:
        raise ValueError("successful execution is missing runner identity")
    provisional = ProofCertificate(
        certificate_id="proof-cert-" + execution.result_sha256[:16],
        schema_version="1.0",
        candidate_id=candidate_id,
        problem_id=entry.binding.problem_id,
        claim_id=entry.binding.claim_id,
        theorem_name=theorem_name,
        theorem_statement=theorem_statement,
        statement_sha256=statement_digest,
        artifact_sha256=artifact_digest,
        source_sha256=execution.source_sha256,
        execution_result_sha256=execution.result_sha256,
        runner_id=execution.runner_id,
        runner_profile=execution.runner_profile,
        lean_version=execution.lean_version,
        checker_attestation_ids=tuple(item.attestation_id for item in accepted),
        checker_attestation_digests=tuple(item.result_sha256 for item in accepted),
        verification_policy="distinct_verifier_ids_and_checker_profiles:" + str(minimum_independent_verifiers),
        verification_status="VERIFIED",
        proof_validity="NOT_VERIFIED",
        result_sha256="",
    )
    digest = _sha256(json.dumps(_payload(provisional), sort_keys=True, separators=(",", ":")).encode())
    return ProofCertificate(**{**provisional.__dict__, "result_sha256": digest})


def validate_proof_certificate(
    certificate: ProofCertificate,
    registry: ExecutionEvidenceRegistry,
    artifact: bytes,
    attestations: Iterable[VerificationAttestation],
    allowed_axioms: Iterable[str] = (),
    minimum_independent_verifiers: int = 2,
) -> None:
    """Revalidate manifest integrity, exact artifact bytes, and current evidence."""
    if not isinstance(certificate, ProofCertificate):
        raise ValueError("certificate must be ProofCertificate")
    if certificate.schema_version != "1.0":
        raise ValueError("unsupported certificate schema version")
    if certificate.proof_validity != "NOT_VERIFIED":
        raise ValueError("certificate cannot assert proof validity")
    if certificate.verification_status != "VERIFIED":
        raise ValueError("certificate does not carry a VERIFIED assessment")
    if not isinstance(artifact, bytes) or _sha256(artifact) != certificate.artifact_sha256:
        raise ValueError("certificate artifact bytes are missing or mismatched")
    if certificate.artifact_sha256 != certificate.source_sha256:
        raise ValueError("artifact/source digest mismatch")
    expected = _sha256(json.dumps(_payload(certificate), sort_keys=True, separators=(",", ":")).encode())
    if certificate.result_sha256 != expected:
        raise ValueError("certificate manifest digest mismatch")
    items = tuple(attestations)
    for item in items:
        _validate_attestation(item)
    by_id = {item.attestation_id: item for item in items}
    if len(by_id) != len(items):
        raise ValueError("duplicate checker attestation")
    observed = tuple(by_id[item_id].result_sha256 if item_id in by_id else None
                     for item_id in certificate.checker_attestation_ids)
    if observed != certificate.checker_attestation_digests:
        raise ValueError("certificate checker provenance is missing or mismatched")
    assessment = assess_independent_verification(
        registry, certificate.candidate_id, certificate.theorem_name, items,
        allowed_axioms=allowed_axioms,
        minimum_independent_verifiers=minimum_independent_verifiers,
    )
    if assessment.status != "VERIFIED":
        raise ValueError("current verification evidence no longer satisfies policy")
    if assessment.execution_result_sha256 != certificate.execution_result_sha256:
        raise ValueError("certificate execution evidence is stale or mismatched")
    if tuple(assessment.accepted_attestation_ids) != certificate.checker_attestation_ids:
        raise ValueError("certificate does not enumerate the complete accepted checker set")
    if _sha256(certificate.theorem_statement.encode("utf-8")) != certificate.statement_sha256:
        raise ValueError("certificate theorem statement digest mismatch")
    matches = [
        entry for entry in registry.entries
        if entry.binding.candidate_id == certificate.candidate_id
        and entry.execution.result_sha256 == certificate.execution_result_sha256
    ]
    if not matches:
        raise ValueError("certificate execution record is not registered")
    entry = matches[0]
    if (
        entry.binding.problem_id != certificate.problem_id
        or entry.binding.claim_id != certificate.claim_id
        or entry.binding.statement != certificate.theorem_statement
        or entry.execution.runner_id != certificate.runner_id
        or entry.execution.runner_profile != certificate.runner_profile
        or entry.execution.lean_version != certificate.lean_version
        or entry.execution.statement_sha256 != certificate.statement_sha256
        or entry.execution.source_sha256 != certificate.source_sha256
    ):
        raise ValueError("certificate execution provenance mismatch")


def certificate_to_dict(certificate: ProofCertificate) -> dict[str, object]:
    """Return deterministic JSON-compatible certificate data."""
    if not isinstance(certificate, ProofCertificate):
        raise ValueError("certificate must be ProofCertificate")
    expected = _sha256(json.dumps(_payload(certificate), sort_keys=True, separators=(",", ":")).encode())
    if certificate.result_sha256 != expected:
        raise ValueError("certificate manifest digest mismatch")
    return {**_payload(certificate), "result_sha256": certificate.result_sha256}
