"""Milestone 212: verify externally produced hardware-backed runner attestations.

This module defines a strict evidence-binding and verification boundary. It does
not implement TPM, TDX, SEV-SNP, or other quote generation. Deployments must
supply trusted signature, trust-root, nonce, and revocation services.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone, timedelta
import hashlib
import json
import re
from typing import Callable

from .isolated_reproduction_runner_211 import ExecutionJob, ExecutionReceipt, validate_receipt

_SHA = re.compile(r"^[0-9a-f]{64}$")
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,255}$")
_STATES = frozenset({"SECURE", "MEASURED", "DEBUG_DISABLED"})


def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is required")


def _digest(value: str, field: str) -> None:
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(f"{field} must be lowercase SHA-256")


def _utc(value: str, field: str) -> datetime:
    _required(value, field)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include timezone")
    return parsed.astimezone(timezone.utc)


def canonical_bytes(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def canonical_sha256(value: object) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


@dataclass(frozen=True)
class HardwareAttestationEnvelope:
    """Signed claims emitted by an external platform attestation service."""
    provider: str
    platform: str
    key_id: str
    runner_id: str
    environment_id: str
    job_id: str
    package_sha256: str
    execution_receipt_sha256: str
    environment_manifest_sha256: str
    profile_id: str
    measurement_sha256: str
    quote_sha256: str
    boot_state: str
    firmware_version: str
    issued_at_utc: str
    expires_at_utc: str
    nonce: str
    signature_b64: str

    def unsigned_payload(self) -> dict:
        return {key: value for key, value in asdict(self).items() if key != "signature_b64"}

    def validate_shape(self) -> "HardwareAttestationEnvelope":
        for field in ("provider", "platform", "key_id", "runner_id", "environment_id",
                      "job_id", "profile_id", "boot_state", "firmware_version", "nonce",
                      "signature_b64"):
            _required(getattr(self, field), field)
        for field in ("package_sha256", "execution_receipt_sha256",
                      "environment_manifest_sha256", "measurement_sha256", "quote_sha256"):
            _digest(getattr(self, field), field)
        if not _ID.fullmatch(self.runner_id) or not _ID.fullmatch(self.environment_id):
            raise ValueError("runner_id and environment_id must be safe identifiers")
        if self.boot_state not in _STATES:
            raise ValueError("unsupported boot_state")
        issued, expires = _utc(self.issued_at_utc, "issued_at_utc"), _utc(
            self.expires_at_utc, "expires_at_utc")
        if expires <= issued:
            raise ValueError("attestation expiry must follow issue time")
        return self


@dataclass(frozen=True)
class RunnerAttestationReceipt:
    provider: str
    platform: str
    key_id: str
    runner_id: str
    environment_id: str
    job_id: str
    package_sha256: str
    execution_receipt_sha256: str
    environment_manifest_sha256: str
    profile_id: str
    measurement_sha256: str
    quote_sha256: str
    boot_state: str
    firmware_version: str
    issued_at_utc: str
    expires_at_utc: str
    envelope_sha256: str
    verified_at_utc: str
    hardware_identity_verified: bool
    blockers: tuple[str, ...]
    receipt_sha256: str


def validate_attestation_receipt(receipt: RunnerAttestationReceipt) -> bool:
    if not isinstance(receipt, RunnerAttestationReceipt):
        raise ValueError("RunnerAttestationReceipt required")
    payload = {k: v for k, v in asdict(receipt).items() if k != "receipt_sha256"}
    if canonical_sha256(payload) != receipt.receipt_sha256:
        raise ValueError("attestation receipt digest mismatch")
    if receipt.hardware_identity_verified and receipt.blockers:
        raise ValueError("verified attestation cannot contain blockers")
    return True


class HardwareRunnerAttestationVerifier:
    """Verify a signed platform claim against an exact Milestone 211 execution."""

    def __init__(
        self,
        *,
        signature_verifier: Callable[[str, bytes, str], bool],
        trust_root_authorizer: Callable[[str, str, str], bool],
        nonce_consumer: Callable[[str, str], bool],
        revocation_checker: Callable[[str], bool],
        approved_platforms: frozenset[tuple[str, str]],
        max_age_seconds: int = 900,
        clock_skew_seconds: int = 60,
    ):
        for name, callback in (("signature_verifier", signature_verifier),
                               ("trust_root_authorizer", trust_root_authorizer),
                               ("nonce_consumer", nonce_consumer),
                               ("revocation_checker", revocation_checker)):
            if not callable(callback):
                raise ValueError(f"{name} callback is required")
        if not approved_platforms:
            raise ValueError("approved platform allowlist is required")
        if isinstance(max_age_seconds, bool) or not isinstance(max_age_seconds, int) or max_age_seconds < 1:
            raise ValueError("max_age_seconds must be positive")
        if isinstance(clock_skew_seconds, bool) or not isinstance(clock_skew_seconds, int) or clock_skew_seconds < 0:
            raise ValueError("clock_skew_seconds must be non-negative")
        self._verify_signature = signature_verifier
        self._authorize_root = trust_root_authorizer
        self._consume_nonce = nonce_consumer
        self._is_revoked = revocation_checker
        self._approved = frozenset(approved_platforms)
        self._max_age = max_age_seconds
        self._skew = clock_skew_seconds

    def verify(self, envelope: HardwareAttestationEnvelope, *,
               job: ExecutionJob, execution: ExecutionReceipt,
               now_utc: str | None = None) -> RunnerAttestationReceipt:
        envelope.validate_shape()
        validate_receipt(execution)
        if not isinstance(job, ExecutionJob):
            raise ValueError("ExecutionJob required")
        now = _utc(now_utc or datetime.now(timezone.utc).isoformat(), "now_utc")
        issued = _utc(envelope.issued_at_utc, "issued_at_utc")
        expires = _utc(envelope.expires_at_utc, "expires_at_utc")
        blockers: list[str] = []

        if (envelope.provider, envelope.platform) not in self._approved:
            blockers.append("PLATFORM_NOT_ALLOWLISTED")
        if not self._authorize_root(envelope.provider, envelope.key_id, envelope.platform):
            blockers.append("UNTRUSTED_ATTESTATION_KEY")
        if issued > now + timedelta(seconds=self._skew):
            blockers.append("ATTESTATION_ISSUED_IN_FUTURE")
        if expires < now - timedelta(seconds=self._skew):
            blockers.append("ATTESTATION_EXPIRED")
        if now - issued > timedelta(seconds=self._max_age):
            blockers.append("ATTESTATION_TOO_OLD")
        if envelope.boot_state not in _STATES:
            blockers.append("BOOT_STATE_NOT_ACCEPTABLE")
        if self._is_revoked(envelope.runner_id):
            blockers.append("RUNNER_IDENTITY_REVOKED")

        bindings = {
            "job_id": (envelope.job_id, job.job_id, execution.job_id),
            "package_sha256": (envelope.package_sha256, job.package_sha256, execution.package_sha256),
            "execution_receipt_sha256": (envelope.execution_receipt_sha256,
                                         execution.receipt_sha256, execution.receipt_sha256),
            "environment_manifest_sha256": (envelope.environment_manifest_sha256,
                                             job.environment_manifest_sha256,
                                             execution.environment_manifest_sha256),
            "profile_id": (envelope.profile_id, job.profile_id, execution.profile_id),
            "runner_id": (envelope.runner_id, execution.runner_id, execution.runner_id),
            "environment_id": (envelope.environment_id, execution.environment_id,
                               execution.environment_id),
        }
        for name, values in bindings.items():
            if len(set(values)) != 1:
                blockers.append("BINDING_MISMATCH:" + name)

        try:
            signature_ok = self._verify_signature(
                envelope.key_id, canonical_bytes(envelope.unsigned_payload()),
                envelope.signature_b64)
        except Exception:
            signature_ok = False
        if signature_ok is not True:
            blockers.append("ATTESTATION_SIGNATURE_INVALID")

        # Consume only after signature and all static binding/policy checks pass.
        # A failed nonce store is fail-closed and cannot produce a verified receipt.
        if not blockers:
            try:
                if self._consume_nonce(envelope.provider, envelope.nonce) is not True:
                    blockers.append("ATTESTATION_NONCE_REPLAY_OR_STORE_FAILURE")
            except Exception:
                blockers.append("ATTESTATION_NONCE_STORE_FAILURE")

        blockers_tuple = tuple(dict.fromkeys(blockers))
        fields = dict(
            provider=envelope.provider, platform=envelope.platform, key_id=envelope.key_id,
            runner_id=envelope.runner_id, environment_id=envelope.environment_id,
            job_id=envelope.job_id, package_sha256=envelope.package_sha256,
            execution_receipt_sha256=envelope.execution_receipt_sha256,
            environment_manifest_sha256=envelope.environment_manifest_sha256,
            profile_id=envelope.profile_id, measurement_sha256=envelope.measurement_sha256,
            quote_sha256=envelope.quote_sha256, boot_state=envelope.boot_state,
            firmware_version=envelope.firmware_version, issued_at_utc=envelope.issued_at_utc,
            expires_at_utc=envelope.expires_at_utc,
            envelope_sha256=canonical_sha256(envelope.unsigned_payload()),
            verified_at_utc=now.isoformat(), hardware_identity_verified=not blockers_tuple,
            blockers=blockers_tuple, receipt_sha256="",
        )
        receipt = RunnerAttestationReceipt(**{**fields, "receipt_sha256": canonical_sha256(
            {k: v for k, v in fields.items() if k != "receipt_sha256"})})
        validate_attestation_receipt(receipt)
        return receipt
