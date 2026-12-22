"""Local, content-addressed storage for externally obtained research artifacts.

No network access or mathematical verification occurs here. The caller must
obtain the file from an authoritative source and supply its immutable revision.
"""
from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path
from urllib.parse import urlparse
from typing import Any

DEFAULT_MAX_BYTES = 100 * 1024 * 1024


def _sha256_file(path: Path, *, max_bytes: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            size += len(chunk)
            if size > max_bytes:
                raise ValueError(f"artifact exceeds maximum allowed size ({max_bytes} bytes)")
            digest.update(chunk)
    return digest.hexdigest(), size


def ingest_artifact_file(
    source_path: str | Path,
    store_dir: str | Path,
    *,
    artifact_id: str,
    kind: str,
    source_url: str,
    source_revision: str,
    media_type: str,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> dict[str, Any]:
    """Hash and copy a local artifact into a SHA-256-addressed store.

    The file is never fetched from the network. HTTPS source URL and an
    immutable revision/commit are required provenance supplied by the caller.
    Existing content-addressed objects are re-hashed before reuse.
    """
    if not all(isinstance(value, str) and value.strip() for value in (
        artifact_id, kind, source_url, source_revision, media_type
    )):
        raise ValueError("artifact_id, kind, source_url, source_revision, and media_type are required")
    parsed = urlparse(source_url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("source_url must be an absolute HTTPS URL")
    if max_bytes <= 0:
        raise ValueError("max_bytes must be positive")

    source = Path(source_path)
    if source.is_symlink() or not source.is_file():
        raise ValueError("source_path must be a regular, non-symlink file")
    digest, size = _sha256_file(source, max_bytes=max_bytes)

    root = Path(store_dir)
    object_dir = root / "sha256" / digest[:2]
    object_dir.mkdir(parents=True, exist_ok=True)
    object_path = object_dir / digest
    if object_path.exists():
        if object_path.is_symlink() or not object_path.is_file():
            raise ValueError("content-addressed object path is not a regular file")
        existing_digest, existing_size = _sha256_file(object_path, max_bytes=max_bytes)
        if existing_digest != digest or existing_size != size:
            raise ValueError("existing content-addressed object failed integrity check")
    else:
        fd, temp_name = tempfile.mkstemp(prefix=".ingest-", dir=object_dir)
        try:
            with os.fdopen(fd, "wb") as target, source.open("rb") as origin:
                while chunk := origin.read(1024 * 1024):
                    target.write(chunk)
                target.flush()
                os.fsync(target.fileno())
            os.replace(temp_name, object_path)
        except Exception:
            try:
                os.unlink(temp_name)
            except FileNotFoundError:
                pass
            raise
        stored_digest, stored_size = _sha256_file(object_path, max_bytes=max_bytes)
        if stored_digest != digest or stored_size != size:
            object_path.unlink(missing_ok=True)
            raise ValueError("stored artifact failed post-write integrity check")

    return {
        "artifact_id": artifact_id,
        "kind": kind,
        "source_url": source_url,
        "source_revision": source_revision,
        "media_type": media_type,
        "original_filename": source.name,
        "byte_count": size,
        "sha256": digest,
        "storage_uri": f"sha256:{digest}",
        "storage_path": str(object_path),
        "ingestion_state": "HASHED",
        "verification_scope": "BYTE_INTEGRITY_ONLY",
        "mathematical_review_state": "NOT_ASSESSED",
    }


def verify_stored_artifact(
    artifact: dict[str, Any],
    *,
    store_dir: str | Path,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> dict[str, Any]:
    """Re-hash a stored object and compare it with its manifest digest."""
    digest = artifact.get("sha256")
    if not isinstance(digest, str) or len(digest) != 64:
        raise ValueError("artifact manifest must contain a 64-character SHA-256")
    if any(char not in "0123456789abcdef" for char in digest.lower()):
        raise ValueError("artifact manifest contains an invalid SHA-256")
    expected = (Path(store_dir) / "sha256" / digest[:2] / digest).resolve()
    root = Path(store_dir).resolve()
    if root not in expected.parents:
        raise ValueError("artifact path escapes the configured store")
    if expected.is_symlink() or not expected.is_file():
        raise FileNotFoundError("content-addressed artifact is missing or not a regular file")
    actual_digest, size = _sha256_file(expected, max_bytes=max_bytes)
    return {
        "valid": actual_digest == digest.lower() and size == artifact.get("byte_count"),
        "expected_sha256": digest.lower(),
        "actual_sha256": actual_digest,
        "expected_byte_count": artifact.get("byte_count"),
        "actual_byte_count": size,
        "verification_scope": "BYTE_INTEGRITY_ONLY",
        "mathematical_review_state": "NOT_ASSESSED",
    }
