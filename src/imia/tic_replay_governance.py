"""Governed retention, backend identity and audit records for TIC replay.

The existing Millennium artifact store supplies content-addressed byte storage.
This module binds those retained bytes to a versioned backend descriptor and an
append-only in-memory replay audit ledger. Persistence of the ledger remains an
external responsibility.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
from typing import Any, Callable

from imia.millennium_artifact_store import ingest_artifact_file, verify_stored_artifact
from imia.tic_finding import TICFinding, canonical_finding_digest
from imia.tic_replay import replay_tic_finding

SCHEMA = "imia.tic-replay-governance.v1"
BACKEND_SCHEMA = "imia.tic-backend-environment.v1"
AUDIT_SCHEMA = "imia.tic-replay-audit.v1"


def _digest(value: Any) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


@dataclass(frozen=True)
class BackendEnvironment:
    backend_id: str
    name: str
    version: str
    runtime: str
    platform: str
    dependencies_sha256: str
    declared_by: str
    created_at: str
    executable_sha256: str | None = None
    container_image_digest: str | None = None
    schema: str = BACKEND_SCHEMA

    def validate(self) -> list[str]:
        errors = []
        for key in ("backend_id", "name", "version", "runtime", "platform",
                    "declared_by", "created_at"):
            if not _text(getattr(self, key)):
                errors.append(f"{key} must be a non-empty string")
        if self.schema != BACKEND_SCHEMA:
            errors.append("unsupported backend environment schema")
        if not _digest(self.dependencies_sha256):
            errors.append("dependencies_sha256 must be a lowercase SHA-256 digest")
        for key in ("executable_sha256", "container_image_digest"):
            value = getattr(self, key)
            if value is not None and not _digest(value):
                errors.append(f"{key} must be a lowercase SHA-256 digest when supplied")
        if self.executable_sha256 is None and self.container_image_digest is None:
            errors.append("an executable or container image digest is required")
        return errors

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def digest(self) -> str:
        return canonical_finding_digest(self.to_dict())


class TICBackendRegistry:
    """In-memory immutable-by-ID registry of declared execution environments."""

    def __init__(self) -> None:
        self._items: dict[str, BackendEnvironment] = {}

    def register(self, environment: BackendEnvironment) -> str:
        if not isinstance(environment, BackendEnvironment):
            raise TypeError("environment must be a BackendEnvironment")
        errors = environment.validate()
        if errors:
            raise ValueError("invalid backend environment: " + "; ".join(errors))
        if environment.backend_id in self._items:
            raise ValueError(f"backend ID already registered: {environment.backend_id}")
        self._items[environment.backend_id] = environment
        return environment.digest()

    def resolve(self, backend_id: str) -> BackendEnvironment:
        try:
            return self._items[backend_id]
        except KeyError as exc:
            raise KeyError(f"unregistered backend environment: {backend_id}") from exc

    def to_dict(self) -> dict[str, Any]:
        return {"schema": BACKEND_SCHEMA,
                "environments": [self._items[k].to_dict() for k in sorted(self._items)]}


def retain_tic_dataset(source_path: str | Path, store_dir: str | Path, *,
                       artifact_id: str, source_url: str, source_revision: str,
                       media_type: str = "application/octet-stream",
                       max_bytes: int = 100 * 1024 * 1024) -> dict[str, Any]:
    """Retain dataset bytes in the existing SHA-256 content-addressed store."""
    return ingest_artifact_file(
        source_path, store_dir, artifact_id=artifact_id, kind="tic-dataset",
        source_url=source_url, source_revision=source_revision,
        media_type=media_type, max_bytes=max_bytes)


def read_retained_tic_dataset(artifact: dict[str, Any], store_dir: str | Path, *,
                              max_bytes: int = 100 * 1024 * 1024) -> bytes:
    """Read and verify a retained object through a no-follow file descriptor."""
    verified = verify_stored_artifact(artifact, store_dir=store_dir, max_bytes=max_bytes)
    if not verified["valid"]:
        raise ValueError("retained dataset failed its manifest integrity check")
    digest = artifact["sha256"]
    root = Path(store_dir).resolve()
    path = root / "sha256" / digest[:2] / digest
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("retained dataset is not a regular file")
        if info.st_size != artifact.get("byte_count") or info.st_size > max_bytes:
            raise ValueError("retained dataset size differs from manifest or limit")
        chunks = []
        remaining = info.st_size
        while remaining:
            chunk = os.read(fd, min(1024 * 1024, remaining))
            if not chunk:
                raise ValueError("retained dataset changed or ended during read")
            chunks.append(chunk)
            remaining -= len(chunk)
        data = b"".join(chunks)
    finally:
        os.close(fd)
    if sha256(data).hexdigest() != digest:
        raise ValueError("retained dataset digest mismatch after read")
    return data


@dataclass(frozen=True)
class ReplayAuditRecord:
    replay_id: str
    finding_id: str
    finding_sha256: str
    artifact_id: str
    dataset_sha256: str
    configuration_sha256: str
    backend_id: str
    backend_sha256: str
    started_at: str
    completed_at: str
    outcome: str
    outcome_sha256: str
    schema: str = AUDIT_SCHEMA

    def validate(self) -> list[str]:
        errors = []
        for key in ("replay_id", "finding_id", "artifact_id", "backend_id",
                    "started_at", "completed_at", "outcome"):
            if not _text(getattr(self, key)):
                errors.append(f"{key} must be a non-empty string")
        for key in ("finding_sha256", "dataset_sha256", "configuration_sha256",
                    "backend_sha256", "outcome_sha256"):
            if not _digest(getattr(self, key)):
                errors.append(f"{key} must be a lowercase SHA-256 digest")
        if self.schema != AUDIT_SCHEMA:
            errors.append("unsupported replay audit schema")
        return errors

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class TICReplayAuditLedger:
    """Append-only in-memory hash chain; export and durable retention are external."""

    def __init__(self) -> None:
        self._records: list[dict[str, Any]] = []

    def append(self, record: ReplayAuditRecord) -> dict[str, Any]:
        if not isinstance(record, ReplayAuditRecord):
            raise TypeError("record must be a ReplayAuditRecord")
        errors = record.validate()
        if errors:
            raise ValueError("invalid replay audit record: " + "; ".join(errors))
        if any(item["record"]["replay_id"] == record.replay_id for item in self._records):
            raise ValueError(f"replay ID already recorded: {record.replay_id}")
        previous = self._records[-1]["entry_sha256"] if self._records else None
        envelope = {"previous_entry_sha256": previous, "record": record.to_dict()}
        entry = {**envelope, "entry_sha256": canonical_finding_digest(envelope)}
        self._records.append(entry)
        return dict(entry)

    def verify(self) -> dict[str, Any]:
        previous = None
        errors = []
        for index, entry in enumerate(self._records):
            envelope = {"previous_entry_sha256": previous, "record": entry["record"]}
            expected = canonical_finding_digest(envelope)
            if entry.get("previous_entry_sha256") != previous:
                errors.append(f"entry {index}: previous digest mismatch")
            if entry.get("entry_sha256") != expected:
                errors.append(f"entry {index}: entry digest mismatch")
            previous = entry.get("entry_sha256")
        return {"valid": not errors, "errors": errors, "record_count": len(self._records),
                "head_sha256": previous, "authentication_established": False}

    def to_dict(self) -> dict[str, Any]:
        return {"schema": AUDIT_SCHEMA, "entries": [dict(x) for x in self._records],
                "verification": self.verify()}


def run_governed_tic_replay(
    finding: TICFinding, artifact: dict[str, Any], store_dir: str | Path,
    configuration: dict[str, Any], backend_registry: TICBackendRegistry,
    backend_id: str, runner: Callable[..., Any], audit_ledger: TICReplayAuditLedger,
    *, replay_id: str, started_at: str, completed_at: str,
) -> dict[str, Any]:
    """Resolve governed inputs, execute W3.6 replay and append an audit record."""
    if not isinstance(finding, TICFinding):
        raise TypeError("finding must be a TICFinding")
    if not isinstance(backend_registry, TICBackendRegistry):
        raise TypeError("backend_registry must be a TICBackendRegistry")
    if not isinstance(audit_ledger, TICReplayAuditLedger):
        raise TypeError("audit_ledger must be a TICReplayAuditLedger")
    environment = backend_registry.resolve(backend_id)
    if environment.validate():
        raise ValueError("registered backend environment is invalid")
    if artifact.get("kind") != "tic-dataset":
        raise ValueError("artifact kind must be tic-dataset")
    dataset_bytes = read_retained_tic_dataset(artifact, store_dir)
    if environment.name != finding.backend.get("name") or environment.version != finding.backend.get("version"):
        raise ValueError("registered backend does not match finding backend name/version")
    result = replay_tic_finding(
        finding, dataset_bytes, configuration,
        {"name": environment.name, "version": environment.version}, runner)
    outcome_digest = canonical_finding_digest(result)
    record = ReplayAuditRecord(
        replay_id=replay_id, finding_id=finding.finding_id,
        finding_sha256=finding.digest(), artifact_id=artifact["artifact_id"],
        dataset_sha256=artifact["sha256"],
        configuration_sha256=canonical_finding_digest(configuration),
        backend_id=backend_id, backend_sha256=environment.digest(),
        started_at=started_at, completed_at=completed_at,
        outcome=result["status"], outcome_sha256=outcome_digest)
    entry = audit_ledger.append(record)
    return {"schema": SCHEMA, "replay": result, "audit_entry": entry,
            "audit_ledger_verification": audit_ledger.verify(),
            "backend_environment_authenticated": False,
            "scientific_truth_established": False}
