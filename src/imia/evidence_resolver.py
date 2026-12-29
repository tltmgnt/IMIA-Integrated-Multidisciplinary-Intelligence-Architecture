"""Read-only, path-confined evidence artifact resolution for IMIA.

This resolver verifies artifact presence and byte identity. It does not
authenticate authorship, prove scientific validity, or authorize claims.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import stat
from typing import Iterable, Mapping

_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
_DEFAULT_MAX_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True)
class EvidenceArtifactRef:
    evidence_id: str
    relative_path: str
    sha256: str
    media_type: str | None = None
    source_commit: str | None = None


@dataclass(frozen=True)
class EvidenceResolution:
    evidence_id: str
    relative_path: str
    status: str
    expected_sha256: str
    actual_sha256: str | None = None
    size_bytes: int | None = None
    detail: str = ""


@dataclass(frozen=True)
class EvidenceResolutionReport:
    repository_root: str
    results: tuple[EvidenceResolution, ...]

    @property
    def complete(self) -> bool:
        return all(item.status == "VERIFIED" for item in self.results)

    @property
    def counts(self) -> Mapping[str, int]:
        statuses = ("VERIFIED", "MISSING", "DIGEST_MISMATCH", "INVALID_REFERENCE",
                    "UNSAFE_PATH", "NOT_REGULAR_FILE", "TOO_LARGE", "READ_ERROR")
        return {status: sum(item.status == status for item in self.results)
                for status in statuses}


def _invalid(ref: EvidenceArtifactRef, status: str, detail: str) -> EvidenceResolution:
    return EvidenceResolution(ref.evidence_id, ref.relative_path, status,
                              ref.sha256, detail=detail)


def _safe_components(relative_path: str) -> tuple[str, ...] | None:
    if not isinstance(relative_path, str) or not relative_path or "\x00" in relative_path:
        return None
    # Evidence paths are repository-relative POSIX paths, independent of host OS.
    if relative_path.startswith("/") or "\\" in relative_path:
        return None
    path = PurePosixPath(relative_path)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        return None
    if not path.parts or ":" in path.parts[0]:
        return None
    return path.parts


def resolve_evidence(
    repository_root: str | os.PathLike[str],
    references: Iterable[EvidenceArtifactRef],
    *,
    max_bytes: int = _DEFAULT_MAX_BYTES,
) -> EvidenceResolutionReport:
    """Verify referenced files under root without following symlinks.

    Reads each artifact once in bounded chunks. A report is read-only and
    preserves input order. Invalid references never trigger filesystem access.
    """
    if not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or max_bytes < 0:
        raise ValueError("max_bytes must be a non-negative integer")
    root = Path(repository_root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("repository_root must be an existing directory")

    results: list[EvidenceResolution] = []
    for ref in references:
        if not isinstance(ref, EvidenceArtifactRef):
            raise TypeError("references must contain EvidenceArtifactRef values")
        if not isinstance(ref.evidence_id, str) or not ref.evidence_id.strip():
            results.append(_invalid(ref, "INVALID_REFERENCE", "evidence_id is required"))
            continue
        if not isinstance(ref.sha256, str) or not _DIGEST_RE.fullmatch(ref.sha256):
            results.append(_invalid(ref, "INVALID_REFERENCE", "sha256 must be lowercase SHA-256 hex"))
            continue
        parts = _safe_components(ref.relative_path)
        if parts is None:
            results.append(_invalid(ref, "UNSAFE_PATH", "path must be a safe repository-relative POSIX path"))
            continue

        current = root
        unsafe = False
        missing = False
        for part in parts:
            current = current / part
            try:
                mode = current.lstat().st_mode
            except FileNotFoundError:
                missing = True
                break
            except OSError as exc:
                results.append(_invalid(ref, "READ_ERROR", str(exc)))
                unsafe = True
                break
            if stat.S_ISLNK(mode):
                results.append(_invalid(ref, "UNSAFE_PATH", "symbolic links are not followed"))
                unsafe = True
                break
        if unsafe:
            continue
        if missing:
            results.append(_invalid(ref, "MISSING", "artifact does not exist"))
            continue

        try:
            flags = os.O_RDONLY
            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW
            fd = os.open(current, flags)
            try:
                info = os.fstat(fd)
                if not stat.S_ISREG(info.st_mode):
                    results.append(_invalid(ref, "NOT_REGULAR_FILE", "artifact is not a regular file"))
                    continue
                if info.st_size > max_bytes:
                    results.append(EvidenceResolution(ref.evidence_id, ref.relative_path,
                        "TOO_LARGE", ref.sha256, size_bytes=info.st_size,
                        detail=f"artifact exceeds {max_bytes} byte limit"))
                    continue
                digest = hashlib.sha256()
                total = 0
                with os.fdopen(fd, "rb", closefd=False) as stream:
                    while True:
                        chunk = stream.read(min(1024 * 1024, max_bytes - total + 1))
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > max_bytes:
                            break
                        digest.update(chunk)
                if total > max_bytes:
                    results.append(EvidenceResolution(ref.evidence_id, ref.relative_path,
                        "TOO_LARGE", ref.sha256, size_bytes=total,
                        detail=f"artifact exceeds {max_bytes} byte limit"))
                    continue
                actual = digest.hexdigest()
                status = "VERIFIED" if actual == ref.sha256 else "DIGEST_MISMATCH"
                results.append(EvidenceResolution(ref.evidence_id, ref.relative_path,
                    status, ref.sha256, actual, total,
                    "" if status == "VERIFIED" else "artifact bytes do not match expected digest"))
            finally:
                os.close(fd)
        except FileNotFoundError:
            results.append(_invalid(ref, "MISSING", "artifact disappeared during resolution"))
        except OSError as exc:
            results.append(_invalid(ref, "READ_ERROR", str(exc)))

    return EvidenceResolutionReport(str(root), tuple(results))


def check_contract_compatibility(
    module_id: str,
    contract_version: str,
    supported_versions: Mapping[str, Iterable[str]],
) -> tuple[bool, str]:
    """Check an exact declared module/version pair; performs no migration."""
    versions = supported_versions.get(module_id)
    if versions is None:
        return False, "unknown module_id"
    if contract_version not in set(versions):
        return False, "unsupported contract_version"
    return True, "supported"
