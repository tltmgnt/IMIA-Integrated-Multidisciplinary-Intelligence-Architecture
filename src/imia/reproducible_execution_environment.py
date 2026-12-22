"""Signed, replay-bound execution environment and supply-chain assurance.

A verified HMAC establishes that a configured key holder signed the manifest.
It does not independently measure the machine, prove isolation, or establish
that the declared environment actually executed the supplied artifact.
"""
from dataclasses import asdict, dataclass
import hashlib
import hmac
import json
import re
from typing import Mapping

from .independent_kernel_replay import (
    IndependentReplayRecord, IndependentReplayRegistry,
    validate_independent_replay_registry,
)
from .lean_kernel_attestation import SignedKernelAttestation


SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
OCI_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
MEASUREMENT_ORIGIN = "RUNNER_DECLARED"
ENVIRONMENT_STATUSES = frozenset({
    "ENVIRONMENT_ATTESTED", "ENVIRONMENT_UNAUTHENTICATED",
    "ENVIRONMENT_MISMATCH", "ENVIRONMENT_INCOMPLETE",
})


@dataclass(frozen=True)
class ExecutionEnvironmentManifest:
    manifest_id: str
    runner_id: str
    environment_id: str
    operating_system: str
    operating_system_version: str
    architecture: str
    lean_version: str
    kernel_version: str
    kernel_binary_sha256: str
    project_manifest_sha256: str
    dependency_lock_sha256: str
    source_sha256: str
    statement_sha256: str
    container_image_digest: str
    build_provenance_sha256: str
    measurement_origin: str = MEASUREMENT_ORIGIN

    def payload(self) -> dict:
        return asdict(self)

    def validate(self) -> None:
        for name in (
            "manifest_id", "runner_id", "environment_id", "operating_system",
            "operating_system_version", "architecture", "lean_version",
            "kernel_version",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(name + " is required")
        for name in (
            "kernel_binary_sha256", "project_manifest_sha256",
            "dependency_lock_sha256", "source_sha256", "statement_sha256",
            "build_provenance_sha256",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or SHA256_RE.fullmatch(value) is None:
                raise ValueError(name + " must be lowercase SHA-256")
        if (not isinstance(self.container_image_digest, str)
                or OCI_DIGEST_RE.fullmatch(self.container_image_digest) is None):
            raise ValueError("container_image_digest must be an OCI sha256 digest")
        if self.measurement_origin != MEASUREMENT_ORIGIN:
            raise ValueError("measurement_origin must remain RUNNER_DECLARED")


@dataclass(frozen=True)
class SignedEnvironmentManifest:
    manifest: ExecutionEnvironmentManifest
    key_id: str
    signature_hmac_sha256: str


@dataclass(frozen=True)
class EnvironmentAssessment:
    assessment_id: str
    replay_id: str
    manifest_id: str
    manifest_sha256: str
    status: str
    authenticated: bool
    reasons: tuple[str, ...]
    assessment_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class EnvironmentAssessmentRegistry:
    records: tuple[EnvironmentAssessment, ...] = ()


def _canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    ).encode("utf-8")


def _sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _digest(value: object) -> str:
    return _sha(_canonical(value))


def _signature_payload(manifest: ExecutionEnvironmentManifest, key_id: str) -> dict:
    return {"key_id": key_id, "manifest": manifest.payload()}


def sign_environment_manifest(
    manifest: ExecutionEnvironmentManifest, *, key_id: str, shared_secret: bytes,
) -> SignedEnvironmentManifest:
    """Sign a runner-declared environment manifest using HMAC-SHA256."""
    manifest.validate()
    if not isinstance(key_id, str) or not key_id.strip():
        raise ValueError("key_id is required")
    if not isinstance(shared_secret, bytes) or len(shared_secret) < 32:
        raise ValueError("shared_secret must contain at least 32 bytes")
    signature = hmac.new(
        shared_secret, _canonical(_signature_payload(manifest, key_id)),
        hashlib.sha256,
    ).hexdigest()
    return SignedEnvironmentManifest(manifest, key_id, signature)


def assess_reproducible_environment(
    signed_manifest: SignedEnvironmentManifest, *,
    trusted_keys: Mapping[str, bytes],
    original_attestation: SignedKernelAttestation,
    replay: IndependentReplayRecord,
) -> EnvironmentAssessment:
    """Authenticate a replay environment and bind it to original and replay evidence.

    The assessment is intentionally conservative: it checks signed declarations
    and exact digest/version consistency. It cannot independently measure the
    host, validate an OCI image, inspect build provenance, or prove isolation.
    """
    if not isinstance(signed_manifest, SignedEnvironmentManifest):
        raise ValueError("SignedEnvironmentManifest required")
    if not isinstance(original_attestation, SignedKernelAttestation):
        raise ValueError("SignedKernelAttestation required")
    if not isinstance(replay, IndependentReplayRecord):
        raise ValueError("IndependentReplayRecord required")
    manifest = signed_manifest.manifest
    manifest.validate()
    payload = original_attestation.payload

    reasons = []
    env_key = trusted_keys.get(signed_manifest.key_id) if isinstance(trusted_keys, Mapping) else None
    env_authenticated = False
    if not isinstance(env_key, bytes) or len(env_key) < 32:
        reasons.append("No trusted shared key is configured for the environment manifest.")
    elif not isinstance(signed_manifest.signature_hmac_sha256, str) or not SHA256_RE.fullmatch(
        signed_manifest.signature_hmac_sha256
    ):
        reasons.append("Environment manifest signature encoding is invalid.")
    else:
        expected = hmac.new(
            env_key, _canonical(_signature_payload(manifest, signed_manifest.key_id)),
            hashlib.sha256,
        ).hexdigest()
        env_authenticated = hmac.compare_digest(
            expected, signed_manifest.signature_hmac_sha256,
        )
        if not env_authenticated:
            reasons.append("Environment manifest HMAC verification failed.")

    original_key = trusted_keys.get(payload.key_id) if isinstance(trusted_keys, Mapping) else None
    original_authenticated = False
    if not isinstance(original_key, bytes) or len(original_key) < 32:
        reasons.append("No trusted shared key is configured for the original kernel attestation.")
    elif not isinstance(original_attestation.signature_hmac_sha256, str) or not SHA256_RE.fullmatch(
        original_attestation.signature_hmac_sha256
    ):
        reasons.append("Original kernel attestation signature encoding is invalid.")
    else:
        original_expected = hmac.new(
            original_key,
            _canonical(asdict(payload)),
            hashlib.sha256,
        ).hexdigest()
        original_authenticated = hmac.compare_digest(
            original_expected, original_attestation.signature_hmac_sha256,
        )
        if not original_authenticated:
            reasons.append("Original kernel attestation HMAC verification failed.")

    authenticated = env_authenticated and original_authenticated
    try:
        validate_independent_replay_registry(IndependentReplayRegistry((replay,)))
    except (TypeError, ValueError) as exc:
        raise ValueError("independent replay record failed integrity validation") from exc

    mismatches = []
    if manifest.runner_id != replay.replay_runner_id:
        mismatches.append("manifest runner ID does not match replay runner")
    if manifest.environment_id != replay.environment_id:
        mismatches.append("manifest environment ID does not match replay environment")
    if manifest.runner_id == payload.runner_id:
        mismatches.append("replay environment runner is not distinct from original runner")
    if manifest.lean_version != payload.lean_version:
        mismatches.append("Lean version differs from original attestation")
    if manifest.kernel_version != payload.kernel_version:
        mismatches.append("kernel version differs from original attestation")
    if manifest.kernel_binary_sha256 != payload.kernel_binary_sha256:
        mismatches.append("kernel binary digest differs from original attestation")
    if manifest.project_manifest_sha256 != payload.project_manifest_sha256:
        mismatches.append("project manifest digest differs from original attestation")
    if manifest.source_sha256 != replay.source_sha256:
        mismatches.append("source digest differs from replay record")
    if manifest.statement_sha256 != payload.statement_sha256:
        mismatches.append("statement digest differs from original attestation")
    if replay.status != "INDEPENDENT_REPLAY_CONFIRMED":
        mismatches.append("independent replay is not confirmed")

    if mismatches:
        reasons.extend(mismatches)
    if not authenticated:
        status = "ENVIRONMENT_UNAUTHENTICATED"
    elif mismatches:
        status = "ENVIRONMENT_MISMATCH"
    else:
        status = "ENVIRONMENT_ATTESTED"
        reasons.append(
            "Signed runner-declared environment metadata matches the authenticated "
            "attestation and independent replay evidence."
        )

    manifest_digest = _digest(manifest.payload())
    fields = {
        "assessment_id": "environment-" + manifest_digest,
        "replay_id": replay.replay_id,
        "manifest_id": manifest.manifest_id,
        "manifest_sha256": manifest_digest,
        "status": status,
        "authenticated": authenticated,
        "reasons": reasons,
        "proof_validity": "NOT_VERIFIED",
        "claim_state_mutated": False,
    }
    return EnvironmentAssessment(
        **{**fields, "reasons": tuple(reasons),
           "assessment_sha256": _digest(fields)}
    )


def append_environment_assessment(
    registry: EnvironmentAssessmentRegistry, record: EnvironmentAssessment,
) -> EnvironmentAssessmentRegistry:
    validate_environment_assessment_registry(registry)
    if not isinstance(record, EnvironmentAssessment):
        raise ValueError("EnvironmentAssessment required")
    if record.assessment_id in {item.assessment_id for item in registry.records}:
        raise ValueError("duplicate environment assessment")
    fields = asdict(record)
    observed = fields.pop("assessment_sha256")
    fields["reasons"] = list(record.reasons)
    if _digest(fields) != observed:
        raise ValueError("environment assessment digest mismatch")
    updated = EnvironmentAssessmentRegistry(registry.records + (record,))
    validate_environment_assessment_registry(updated)
    return updated


def validate_environment_assessment_registry(
    registry: EnvironmentAssessmentRegistry,
) -> None:
    if not isinstance(registry, EnvironmentAssessmentRegistry):
        raise ValueError("EnvironmentAssessmentRegistry required")
    ids = set()
    for record in registry.records:
        if record.assessment_id in ids:
            raise ValueError("duplicate environment assessment")
        ids.add(record.assessment_id)
        if record.status not in ENVIRONMENT_STATUSES:
            raise ValueError("unsupported environment assessment status")
        if record.proof_validity != "NOT_VERIFIED" or record.claim_state_mutated:
            raise ValueError("environment assessment cannot change proof state")
        fields = asdict(record)
        observed = fields.pop("assessment_sha256")
        fields["reasons"] = list(record.reasons)
        if _digest(fields) != observed:
            raise ValueError("environment assessment digest mismatch")
