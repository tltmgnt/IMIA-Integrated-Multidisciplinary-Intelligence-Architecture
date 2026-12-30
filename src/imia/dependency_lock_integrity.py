"""Fail-closed integrity check for archived dependency lockfiles.

This checks byte identity only. It does not establish package safety, publisher
identity, vulnerability status, or reproducible-build equivalence.
"""
from __future__ import annotations

import hashlib
from typing import Any

DEPENDENCY_LOCK_SCHEMA = "imia.dependency-lock-integrity.v1"


def verify_dependency_lock_artifact(
    source_lock: bytes | None,
    archived_lock: bytes | None,
) -> dict[str, Any]:
    """Require an archived lockfile to be byte-identical to the build input."""
    if source_lock is None:
        return _result("MISSING_SOURCE_LOCK", None, None)
    if not isinstance(source_lock, bytes):
        return _result("INVALID_SOURCE_LOCK_TYPE", None, None)
    if archived_lock is None:
        return _result("MISSING_ARCHIVED_LOCK", hashlib.sha256(source_lock).hexdigest(), None)
    if not isinstance(archived_lock, bytes):
        return _result(
            "INVALID_ARCHIVED_LOCK_TYPE",
            hashlib.sha256(source_lock).hexdigest(),
            None,
        )

    source_digest = hashlib.sha256(source_lock).hexdigest()
    archived_digest = hashlib.sha256(archived_lock).hexdigest()
    return _result(
        "MATCH" if source_digest == archived_digest else "DIGEST_MISMATCH",
        source_digest,
        archived_digest,
    )


def _result(
    status: str,
    source_sha256: str | None,
    archived_sha256: str | None,
) -> dict[str, Any]:
    return {
        "schema": DEPENDENCY_LOCK_SCHEMA,
        "valid": status == "MATCH",
        "status": status,
        "source_sha256": source_sha256,
        "archived_sha256": archived_sha256,
        "dependency_graph_authenticated": False,
        "dependency_safety_established": False,
        "vulnerability_status_established": False,
        "reproducible_build_established": False,
    }
