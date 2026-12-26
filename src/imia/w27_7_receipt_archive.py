"""W27.7 independently retainable and verifiable trust-anchor receipt archives.

Archives preserve the service-signed receipt chain outside the live anchor DB.
They support audit/recovery comparison; they never mutate or restore trust state.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from collections.abc import Mapping, Sequence
from typing import Any

from imia.w27_5_trust_anchor import _canonical, _fp, verify_anchor_receipt

ARCHIVE_SCHEMA = "imia.w27-7-receipt-archive.v1"
MAX_ARCHIVE_BYTES = 16 * 1024 * 1024


class ReceiptArchiveError(ValueError):
    """Malformed, incomplete, inconsistent, or unsafe receipt archive."""


def _no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ReceiptArchiveError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _archive_digest(payload: Mapping[str, Any]) -> str:
    return hashlib.sha256(_canonical(dict(payload))).hexdigest()


def create_receipt_archive(*, root_fingerprint: str, receipts: Sequence[Mapping[str, Any]],
                           service_public_key: Any) -> dict[str, Any]:
    """Build a canonical archive only from a complete, valid receipt chain."""
    if not isinstance(root_fingerprint, str) or len(root_fingerprint) != 64:
        raise ReceiptArchiveError("root_fingerprint must be lowercase SHA-256")
    if any(c not in "0123456789abcdef" for c in root_fingerprint):
        raise ReceiptArchiveError("root_fingerprint must be lowercase SHA-256")
    if isinstance(receipts, (str, bytes)) or not isinstance(receipts, Sequence):
        raise ReceiptArchiveError("receipts must be an ordered sequence")
    copied = [dict(item) if isinstance(item, Mapping) else item for item in receipts]
    _verify_chain(root_fingerprint, copied, service_public_key)
    payload = {
        "schema": ARCHIVE_SCHEMA,
        "root_fingerprint": root_fingerprint,
        "service_key_fingerprint": _fp(service_public_key),
        "receipt_count": len(copied),
        "receipts": copied,
    }
    payload["archive_sha256"] = _archive_digest(payload)
    return payload


def _verify_chain(root_fingerprint: str, receipts: Sequence[Any], service_public_key: Any):
    previous_digest = None
    previous_snapshot = None
    seen_ids = set()
    for expected_sequence, receipt in enumerate(receipts, start=1):
        if not isinstance(receipt, Mapping):
            raise ReceiptArchiveError(f"receipt {expected_sequence} must be an object")
        verified = verify_anchor_receipt(receipt=receipt, receipt_public_key=service_public_key)
        if not verified["valid"]:
            raise ReceiptArchiveError(
                f"receipt {expected_sequence} signature/integrity invalid: "
                + "; ".join(verified["errors"])
            )
        if receipt.get("root_fingerprint") != root_fingerprint:
            raise ReceiptArchiveError(f"receipt {expected_sequence} belongs to another root")
        expected = receipt.get("expected_sequence")
        next_seq = receipt.get("next_sequence")
        if (isinstance(expected, bool) or not isinstance(expected, int) or
                expected != expected_sequence - 1 or isinstance(next_seq, bool) or
                not isinstance(next_seq, int) or next_seq != expected_sequence):
            raise ReceiptArchiveError(f"receipt {expected_sequence} has a sequence gap or replay")
        if receipt.get("expected_snapshot_sha256") != previous_snapshot:
            raise ReceiptArchiveError(f"receipt {expected_sequence} predecessor snapshot mismatch")
        if receipt.get("previous_event_sha256") != previous_digest:
            raise ReceiptArchiveError(f"receipt {expected_sequence} predecessor receipt mismatch")
        request_id = receipt.get("request_id")
        if not isinstance(request_id, str) or not request_id.strip() or request_id in seen_ids:
            raise ReceiptArchiveError(f"receipt {expected_sequence} request ID missing or repeated")
        seen_ids.add(request_id)
        previous_digest = receipt.get("receipt_sha256")
        previous_snapshot = receipt.get("next_snapshot_sha256")
    return {
        "head_sequence": len(receipts),
        "head_snapshot_sha256": previous_snapshot,
        "head_receipt_sha256": previous_digest,
    }


def verify_receipt_archive(*, archive: Mapping[str, Any], service_public_key: Any) -> dict[str, Any]:
    """Verify archive bytes' canonical digest, configured signer, and full chain."""
    try:
        if not isinstance(archive, Mapping) or archive.get("schema") != ARCHIVE_SCHEMA:
            raise ReceiptArchiveError("unsupported receipt archive schema")
        required = {"schema", "root_fingerprint", "service_key_fingerprint",
                    "receipt_count", "receipts", "archive_sha256"}
        if set(archive) != required:
            raise ReceiptArchiveError("receipt archive fields are missing or unexpected")
        if archive.get("service_key_fingerprint") != _fp(service_public_key):
            raise ReceiptArchiveError("archive service key fingerprint mismatch")
        root = archive.get("root_fingerprint")
        if (not isinstance(root, str) or len(root) != 64 or
                any(c not in "0123456789abcdef" for c in root)):
            raise ReceiptArchiveError("root_fingerprint must be lowercase SHA-256")
        receipts = archive.get("receipts")
        receipt_count = archive.get("receipt_count")
        if (not isinstance(receipts, list) or isinstance(receipt_count, bool)
                or not isinstance(receipt_count, int) or receipt_count < 0):
            raise ReceiptArchiveError("archive receipts/count are malformed")
        if receipt_count != len(receipts):
            raise ReceiptArchiveError("archive receipt count mismatch")
        unsigned = {k: v for k, v in archive.items() if k != "archive_sha256"}
        if archive.get("archive_sha256") != _archive_digest(unsigned):
            raise ReceiptArchiveError("archive digest mismatch")
        head = _verify_chain(archive.get("root_fingerprint"), receipts, service_public_key)
        return {"valid": True, "errors": [], "root_fingerprint": archive["root_fingerprint"],
                "service_key_fingerprint": archive["service_key_fingerprint"],
                "receipt_count": len(receipts), **head,
                "trusted_timestamp_established": False,
                "independent_retention_established": False,
                "scientific_truth_established": False}
    except Exception as exc:
        if isinstance(exc, ReceiptArchiveError):
            message = str(exc)
        else:
            message = f"receipt archive verification failed: {exc}"
        return {"valid": False, "errors": [message], "receipt_count": None,
                "trusted_timestamp_established": False,
                "independent_retention_established": False,
                "scientific_truth_established": False}


def write_receipt_archive(*, archive: Mapping[str, Any], destination: str | Path,
                          service_public_key: Any) -> dict[str, Any]:
    """Create a new archive file exclusively; never overwrite an existing path."""
    verified = verify_receipt_archive(archive=archive, service_public_key=service_public_key)
    if not verified["valid"]:
        raise ReceiptArchiveError("refusing to persist invalid archive: " + "; ".join(verified["errors"]))
    path = Path(destination)
    data = _canonical(dict(archive)) + b"\n"
    if len(data) > MAX_ARCHIVE_BYTES:
        raise ReceiptArchiveError("archive exceeds size limit")
    try:
        with path.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError as exc:
        raise ReceiptArchiveError("refusing to overwrite an existing archive") from exc
    except OSError as exc:
        raise ReceiptArchiveError(f"archive write failed: {exc}") from exc
    return {"written": True, "path": str(path), "bytes": len(data),
            "archive_sha256": archive["archive_sha256"],
            "independent_retention_established": False}


def read_receipt_archive(*, source: str | Path, service_public_key: Any) -> dict[str, Any]:
    """Read a bounded archive, reject duplicate keys, and verify before returning it."""
    path = Path(source)
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_ARCHIVE_BYTES + 1)
    except OSError as exc:
        raise ReceiptArchiveError(f"archive read failed: {exc}") from exc
    if len(raw) > MAX_ARCHIVE_BYTES:
        raise ReceiptArchiveError("archive exceeds size limit")
    try:
        archive = json.loads(raw.decode("utf-8"), object_pairs_hook=_no_duplicate_keys)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ReceiptArchiveError(f"archive is not valid UTF-8 JSON: {exc}") from exc
    result = verify_receipt_archive(archive=archive, service_public_key=service_public_key)
    if not result["valid"]:
        raise ReceiptArchiveError("archive verification failed: " + "; ".join(result["errors"]))
    return {"archive": archive, "verification": result}


def classify_receipt_recovery(*, archive_verification: Mapping[str, Any],
                              local_sequence: int,
                              local_snapshot_sha256: str | None) -> dict[str, Any]:
    """Compare a verified external receipt archive with local state; never mutate."""
    if not isinstance(archive_verification, Mapping) or archive_verification.get("valid") is not True:
        raise ReceiptArchiveError("a verified receipt archive is required")
    remote_sequence = archive_verification.get("head_sequence")
    remote_digest = archive_verification.get("head_snapshot_sha256")
    for label, sequence, digest in (("local", local_sequence, local_snapshot_sha256),
                                    ("archive", remote_sequence, remote_digest)):
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 0:
            raise ReceiptArchiveError(f"{label} sequence must be a non-negative integer")
        if (sequence == 0 and digest is not None) or (sequence > 0 and
                (not isinstance(digest, str) or len(digest) != 64 or
                 any(c not in "0123456789abcdef" for c in digest))):
            raise ReceiptArchiveError(f"{label} sequence/digest pair is malformed")
    if (local_sequence, local_snapshot_sha256) == (remote_sequence, remote_digest):
        state, action = "SYNCHRONIZED", "continue only after verifying the current remote signed head"
    elif remote_sequence == local_sequence + 1:
        state, action = "ARCHIVE_AHEAD_ONE", "investigate and obtain operator approval; do not mutate local state automatically"
    elif local_sequence == remote_sequence + 1:
        state, action = "LOCAL_AHEAD_ONE", "investigate ambiguous update; retry only the original request ID"
    else:
        state, action = "DIVERGED", "fail closed; preserve both states and investigate"
    return {"state": state, "automatic_mutation": False, "action": action,
            "independent_retention_established": False,
            "scientific_truth_established": False}
