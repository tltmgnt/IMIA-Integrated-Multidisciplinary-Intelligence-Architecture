"""Milestone 211: policy-gated dispatch to an externally isolated reproduction runner.

This module never executes research code locally. A deployment supplies a trusted
ExecutionBackend that dispatches to a separately isolated worker and returns raw
execution evidence. Backend identity, isolation, and signatures remain trust-root
responsibilities; a callback response is not itself proof of mathematical truth.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Mapping, Protocol

from .cross_institutional_reproduction_210 import ReproductionPackage

_SHA = re.compile(r"^[0-9a-f]{64}$")
_ALLOWED_STATUSES = frozenset({"COMPLETED", "TIMED_OUT", "FAILED", "REJECTED"})


def sha256(data: bytes) -> str:
    if not isinstance(data, bytes):
        raise ValueError("artifact content must be bytes")
    return hashlib.sha256(data).hexdigest()


def canonical_digest(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                         allow_nan=False).encode("utf-8")
    return sha256(payload)


def _required(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required")


def _utc(value: str, name: str) -> datetime:
    _required(value, name)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{name} must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{name} must include a timezone")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class RunnerProfile:
    profile_id: str
    toolchain_manifest_sha256: str
    max_runtime_seconds: int
    max_output_bytes: int
    network_disabled_required: bool = True
    isolation_class: str = "CONTAINER_OR_VM"
    
    def validate(self) -> "RunnerProfile":
        _required(self.profile_id, "profile_id")
        if not _SHA.fullmatch(self.toolchain_manifest_sha256):
            raise ValueError("toolchain_manifest_sha256 must be lowercase SHA-256")
        if isinstance(self.max_runtime_seconds, bool) or not 1 <= self.max_runtime_seconds <= 7200:
            raise ValueError("max_runtime_seconds must be 1..7200")
        if isinstance(self.max_output_bytes, bool) or not 1024 <= self.max_output_bytes <= 10_000_000:
            raise ValueError("max_output_bytes must be 1024..10000000")
        if self.isolation_class not in {"CONTAINER_OR_VM"}:
            raise ValueError("unsupported isolation class")
        if not isinstance(self.network_disabled_required, bool):
            raise ValueError("network_disabled_required must be boolean")
        return self


@dataclass(frozen=True)
class ExecutionJob:
    job_id: str
    package_sha256: str
    problem_id: str
    statement_sha256: str
    source_sha256: str
    project_manifest_sha256: str
    toolchain_manifest_sha256: str
    environment_manifest_sha256: str
    profile_id: str
    runtime_limit_seconds: int
    output_limit_bytes: int
    network_disabled_required: bool
    artifact_digests: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class BackendResult:
    job_id: str
    status: str
    runner_id: str
    environment_id: str
    environment_manifest_sha256: str
    started_at_utc: str
    completed_at_utc: str
    exit_code: int | None
    timed_out: bool
    network_disabled: bool
    isolation_class: str
    result_bytes: bytes
    stdout_bytes: bytes
    stderr_bytes: bytes


class ExecutionBackend(Protocol):
    """Trusted deployment adapter; must execute only inside its isolated worker."""
    def dispatch(self, job: ExecutionJob, artifacts: Mapping[str, bytes]) -> BackendResult: ...


@dataclass(frozen=True)
class ExecutionReceipt:
    job_id: str
    package_sha256: str
    problem_id: str
    profile_id: str
    runner_id: str
    environment_id: str
    environment_manifest_sha256: str
    started_at_utc: str
    completed_at_utc: str
    status: str
    exit_code: int | None
    timed_out: bool
    network_disabled: bool
    isolation_class: str
    result_sha256: str
    stdout_sha256: str
    stderr_sha256: str
    stdout_truncated: bool
    stderr_truncated: bool
    execution_accepted: bool
    blockers: tuple[str, ...]
    receipt_sha256: str


def validate_receipt(receipt: ExecutionReceipt) -> bool:
    if not isinstance(receipt, ExecutionReceipt):
        raise ValueError("ExecutionReceipt required")
    payload = {key: value for key, value in asdict(receipt).items() if key != "receipt_sha256"}
    if canonical_digest(payload) != receipt.receipt_sha256:
        raise ValueError("execution receipt digest mismatch")
    if receipt.status not in _ALLOWED_STATUSES:
        raise ValueError("unsupported execution status")
    if receipt.execution_accepted and receipt.blockers:
        raise ValueError("accepted execution cannot contain blockers")
    if receipt.execution_accepted and (receipt.status != "COMPLETED" or receipt.exit_code != 0
                                       or receipt.timed_out):
        raise ValueError("accepted execution requires completed zero-exit run")
    return True


class IsolatedReproductionRunner:
    """Dispatch exact package artifacts to an allowlisted external runner profile."""

    def __init__(self, profiles: Mapping[str, RunnerProfile], backend: ExecutionBackend):
        if not isinstance(profiles, Mapping) or not profiles:
            raise ValueError("at least one allowlisted runner profile is required")
        if not callable(getattr(backend, "dispatch", None)):
            raise ValueError("backend must implement dispatch(job, artifacts)")
        checked = {}
        for key, profile in profiles.items():
            profile.validate()
            if key != profile.profile_id:
                raise ValueError("profile map key must equal profile_id")
            checked[key] = profile
        self._profiles = checked
        self._backend = backend

    def execute(self, package: ReproductionPackage, *, profile_id: str,
                artifacts: Mapping[str, bytes], job_id: str) -> ExecutionReceipt:
        package.validate()
        _required(job_id, "job_id")
        profile = self._profiles.get(profile_id)
        if profile is None:
            raise ValueError("runner profile is not allowlisted")
        if package.toolchain_manifest_sha256 != profile.toolchain_manifest_sha256:
            raise ValueError("package toolchain does not match allowlisted profile")
        if not isinstance(artifacts, Mapping) or not artifacts:
            raise ValueError("exact package artifacts are required")
        expected = {
            "source": package.source_sha256,
            "project_manifest": package.project_manifest_sha256,
            "toolchain_manifest": package.toolchain_manifest_sha256,
            "environment_manifest": package.environment_manifest_sha256,
        }
        if set(artifacts) != set(expected):
            raise ValueError("artifact set must exactly match required package inputs")
        normalized = {}
        for name, expected_digest in expected.items():
            content = artifacts[name]
            if not isinstance(content, bytes) or not content:
                raise ValueError(f"{name} bytes are required")
            if sha256(content) != expected_digest:
                raise ValueError(f"{name} digest mismatch")
            normalized[name] = content
        job = ExecutionJob(
            job_id=job_id, package_sha256=package.package_sha256,
            problem_id=package.problem_id, statement_sha256=package.statement_sha256,
            source_sha256=package.source_sha256,
            project_manifest_sha256=package.project_manifest_sha256,
            toolchain_manifest_sha256=package.toolchain_manifest_sha256,
            environment_manifest_sha256=package.environment_manifest_sha256,
            profile_id=profile.profile_id, runtime_limit_seconds=profile.max_runtime_seconds,
            output_limit_bytes=profile.max_output_bytes,
            network_disabled_required=profile.network_disabled_required,
            artifact_digests=tuple(sorted((name, sha256(data)) for name, data in normalized.items())),
        )
        result = self._backend.dispatch(job, normalized)
        if not isinstance(result, BackendResult):
            raise ValueError("backend returned an invalid result type")
        blockers = []
        if result.job_id != job.job_id:
            blockers.append("BACKEND_JOB_ID_MISMATCH")
        if result.status not in _ALLOWED_STATUSES:
            blockers.append("BACKEND_STATUS_INVALID")
        try:
            started, completed = _utc(result.started_at_utc, "started_at_utc"), _utc(
                result.completed_at_utc, "completed_at_utc")
            if completed < started:
                blockers.append("EXECUTION_TIME_ORDER_INVALID")
        except ValueError:
            blockers.append("EXECUTION_TIMESTAMP_INVALID")
        if not _SHA.fullmatch(result.environment_manifest_sha256):
            blockers.append("ENVIRONMENT_DIGEST_INVALID")
        elif result.environment_manifest_sha256 != package.environment_manifest_sha256:
            blockers.append("ENVIRONMENT_MANIFEST_MISMATCH")
        if not result.runner_id or not result.environment_id:
            blockers.append("RUNNER_OR_ENVIRONMENT_ID_MISSING")
        if result.isolation_class != profile.isolation_class:
            blockers.append("ISOLATION_CLASS_MISMATCH")
        if profile.network_disabled_required and result.network_disabled is not True:
            blockers.append("NETWORK_ISOLATION_NOT_CONFIRMED")
        if result.timed_out or result.status == "TIMED_OUT":
            blockers.append("EXECUTION_TIMED_OUT")
        if result.status != "COMPLETED" or result.exit_code != 0:
            blockers.append("EXECUTION_DID_NOT_COMPLETE_SUCCESSFULLY")
        for field in ("result_bytes", "stdout_bytes", "stderr_bytes"):
            if not isinstance(getattr(result, field), bytes):
                blockers.append("BACKEND_OUTPUT_INVALID:" + field)
        if not isinstance(result.result_bytes, bytes):
            result_bytes = b""
        else:
            result_bytes = result.result_bytes
        if not isinstance(result.stdout_bytes, bytes):
            stdout = b""
        else:
            stdout = result.stdout_bytes
        if not isinstance(result.stderr_bytes, bytes):
            stderr = b""
        else:
            stderr = result.stderr_bytes
        stdout_truncated = len(stdout) > profile.max_output_bytes
        stderr_truncated = len(stderr) > profile.max_output_bytes
        if stdout_truncated or stderr_truncated:
            blockers.append("OUTPUT_LIMIT_EXCEEDED")
        if sha256(result_bytes) != package.expected_result_sha256:
            blockers.append("EXPECTED_RESULT_DIGEST_MISMATCH")
        blockers = tuple(dict.fromkeys(blockers))
        accepted = not blockers
        fields = dict(
            job_id=job.job_id, package_sha256=package.package_sha256,
            problem_id=package.problem_id, profile_id=profile.profile_id,
            runner_id=result.runner_id or "", environment_id=result.environment_id or "",
            environment_manifest_sha256=result.environment_manifest_sha256,
            started_at_utc=result.started_at_utc, completed_at_utc=result.completed_at_utc,
            status=result.status, exit_code=result.exit_code, timed_out=result.timed_out,
            network_disabled=result.network_disabled, isolation_class=result.isolation_class,
            result_sha256=sha256(result_bytes), stdout_sha256=sha256(stdout[:profile.max_output_bytes]),
            stderr_sha256=sha256(stderr[:profile.max_output_bytes]),
            stdout_truncated=stdout_truncated, stderr_truncated=stderr_truncated,
            execution_accepted=accepted, blockers=blockers, receipt_sha256="",
        )
        receipt = ExecutionReceipt(**{**fields, "receipt_sha256": canonical_digest(
            {key: value for key, value in fields.items() if key != "receipt_sha256"})})
        validate_receipt(receipt)
        return receipt
