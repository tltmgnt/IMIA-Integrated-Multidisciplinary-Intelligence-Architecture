"""Independent, fail-closed verification boundary for BURA-Ω outputs.

A verifier is an injected implementation distinct from the result generator. This
module records what that verifier actually reports; it does not certify that a
person, organization, machine, or mathematical proof is trustworthy.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Any, Protocol


SCHEMA = "imia.bura-independent-verification.v1"


def canonical_digest(value: Any) -> str:
    """SHA-256 of canonical JSON; integrity identifier, not authentication."""
    payload = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return sha256(payload).hexdigest()


class VerificationStatus(str, Enum):
    REPRODUCED = "REPRODUCED"
    REJECTED = "REJECTED"
    INCONCLUSIVE = "INCONCLUSIVE"
    BLOCKED = "BLOCKED"


@dataclass(frozen=True)
class VerificationRequest:
    result_id: str
    generator_id: str
    artifact: dict[str, Any]
    evidence_refs: tuple[str, ...]
    artifact_digest: str

    @classmethod
    def from_artifact(
        cls,
        *,
        result_id: str,
        generator_id: str,
        artifact: dict[str, Any],
        evidence_refs: tuple[str, ...] | list[str],
    ) -> "VerificationRequest":
        snapshot = deepcopy(artifact)
        return cls(
            result_id=result_id,
            generator_id=generator_id,
            artifact=snapshot,
            evidence_refs=tuple(evidence_refs),
            artifact_digest=canonical_digest(snapshot),
        )


@dataclass(frozen=True)
class VerifierAssessment:
    verifier_id: str
    status: VerificationStatus
    rationale: str
    evidence_refs: tuple[str, ...] = ()
    checked_artifact_digest: str = ""


class IndependentVerifier(Protocol):
    """Implementations must independently inspect/recompute the supplied result."""

    verifier_id: str

    def verify(self, request: VerificationRequest) -> VerifierAssessment:
        ...


@dataclass(frozen=True)
class VerificationRecord:
    schema: str
    result_id: str
    generator_id: str
    verifier_id: str | None
    status: str
    artifact_digest: str
    source_evidence_refs: tuple[str, ...]
    verification_evidence_refs: tuple[str, ...]
    rationale: str
    errors: tuple[str, ...]
    knowledge_promoted: bool = False
    scientific_truth_established: bool = False
    mathematical_proof_established: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class BURAIndependentVerifier:
    """Run a distinct verifier and preserve a fail-closed, auditable outcome."""

    def verify(
        self,
        request: VerificationRequest,
        verifier: IndependentVerifier | None,
    ) -> VerificationRecord:
        errors: list[str] = []
        if not isinstance(request, VerificationRequest):
            raise TypeError("request must be a VerificationRequest")

        if not request.result_id.strip():
            errors.append("result_id is required")
        if not request.generator_id.strip():
            errors.append("generator_id is required")
        if not isinstance(request.artifact, dict) or not request.artifact:
            errors.append("source artifact is missing or empty")
        if not request.evidence_refs or any(
            not isinstance(ref, str) or not ref.strip()
            for ref in request.evidence_refs
        ):
            errors.append("source evidence references are required")
        try:
            actual_digest = canonical_digest(request.artifact)
        except (TypeError, ValueError):
            actual_digest = ""
            errors.append("source artifact is not canonical JSON")
        if not request.artifact_digest or actual_digest != request.artifact_digest:
            errors.append("source artifact digest mismatch")

        if verifier is None:
            errors.append("independent verifier is not configured")
            return self._blocked(request, errors)

        verifier_id = getattr(verifier, "verifier_id", None)
        if not isinstance(verifier_id, str) or not verifier_id.strip():
            errors.append("verifier identity is missing")
        elif verifier_id == request.generator_id:
            errors.append("verifier identity must differ from generator identity")

        if errors:
            return self._blocked(request, errors, verifier_id=verifier_id)

        # Pass a detached snapshot so verifier mutation cannot alter the caller's
        # original request artifact or its digest.
        detached = VerificationRequest(
            result_id=request.result_id,
            generator_id=request.generator_id,
            artifact=deepcopy(request.artifact),
            evidence_refs=tuple(request.evidence_refs),
            artifact_digest=request.artifact_digest,
        )
        try:
            assessment = verifier.verify(detached)
        except Exception as exc:  # fail closed; retain only exception class/message
            errors.append(f"verifier execution failed: {type(exc).__name__}: {exc}")
            return self._blocked(request, errors, verifier_id=verifier_id)

        if not isinstance(assessment, VerifierAssessment):
            errors.append("verifier returned an invalid assessment object")
            return self._blocked(request, errors, verifier_id=verifier_id)
        if assessment.verifier_id != verifier_id:
            errors.append("assessment verifier identity does not match configured verifier")
        if assessment.checked_artifact_digest != request.artifact_digest:
            errors.append("verifier did not attest to the exact source artifact digest")
        if not isinstance(assessment.status, VerificationStatus):
            errors.append("verifier returned an unsupported status")
        if not assessment.rationale.strip():
            errors.append("verifier rationale is required")
        if not assessment.evidence_refs or any(
            not isinstance(ref, str) or not ref.strip()
            for ref in assessment.evidence_refs
        ):
            errors.append("verification evidence references are required")

        if errors:
            return self._blocked(request, errors, verifier_id=verifier_id)

        return VerificationRecord(
            schema=SCHEMA,
            result_id=request.result_id,
            generator_id=request.generator_id,
            verifier_id=verifier_id,
            status=assessment.status.value,
            artifact_digest=request.artifact_digest,
            source_evidence_refs=tuple(request.evidence_refs),
            verification_evidence_refs=tuple(assessment.evidence_refs),
            rationale=assessment.rationale,
            errors=(),
        )

    @staticmethod
    def _blocked(
        request: VerificationRequest,
        errors: list[str],
        *,
        verifier_id: str | None = None,
    ) -> VerificationRecord:
        try:
            digest = canonical_digest(request.artifact)
        except (TypeError, ValueError):
            digest = ""
        return VerificationRecord(
            schema=SCHEMA,
            result_id=request.result_id,
            generator_id=request.generator_id,
            verifier_id=verifier_id if isinstance(verifier_id, str) else None,
            status=VerificationStatus.BLOCKED.value,
            artifact_digest=digest,
            source_evidence_refs=tuple(request.evidence_refs),
            verification_evidence_refs=(),
            rationale="Verification failed closed; no acceptance or promotion occurred.",
            errors=tuple(errors),
        )
