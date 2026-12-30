"""Shared canonical contracts for ALR-04/05/06 assurance records.

This module defines byte-stable JSON digests and strict SHA-256 validation.
It is a serialization contract, not a trust root or scientific truth oracle.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Mapping

_HEX_SHA256 = re.compile(r"^[0-9a-f]{64}$")
CONTRACT_VERSION = "imia.alr-assurance-contract.v1"


class ALRAssuranceContractError(ValueError):
    """Raised when an assurance record violates the shared contract."""


def canonical_bytes(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ALRAssuranceContractError("value is not canonical finite JSON") from exc


def sha256_hex(value: bytes) -> str:
    if not isinstance(value, bytes):
        raise TypeError("sha256 input must be bytes")
    return hashlib.sha256(value).hexdigest()


def canonical_digest(value: Any) -> str:
    return sha256_hex(canonical_bytes(value))


def require_digest(value: str, field: str = "digest") -> str:
    if not isinstance(value, str) or not _HEX_SHA256.fullmatch(value):
        raise ALRAssuranceContractError(f"{field} must be lowercase SHA-256 hex")
    return value


def require_nonempty(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ALRAssuranceContractError(f"{field} must be a non-empty string")
    return value


def make_record(*, record_type: str, payload: Mapping[str, Any],
                previous_digest: str | None = None) -> dict[str, Any]:
    require_nonempty(record_type, "record_type")
    if not isinstance(payload, Mapping):
        raise ALRAssuranceContractError("payload must be a mapping")
    if previous_digest is not None:
        require_digest(previous_digest, "previous_digest")
    body = {
        "contract": CONTRACT_VERSION,
        "record_type": record_type,
        "payload": dict(payload),
        "previous_digest": previous_digest,
    }
    return {**body, "record_digest": canonical_digest(body)}


def verify_record(record: Mapping[str, Any]) -> bool:
    if not isinstance(record, Mapping):
        raise ALRAssuranceContractError("record must be a mapping")
    expected = {"contract", "record_type", "payload", "previous_digest", "record_digest"}
    if set(record) != expected or record.get("contract") != CONTRACT_VERSION:
        raise ALRAssuranceContractError("record shape or contract version is invalid")
    require_nonempty(record["record_type"], "record_type")
    if not isinstance(record["payload"], Mapping):
        raise ALRAssuranceContractError("payload must be an object")
    if record["previous_digest"] is not None:
        require_digest(record["previous_digest"], "previous_digest")
    require_digest(record["record_digest"], "record_digest")
    body = {key: record[key] for key in expected if key != "record_digest"}
    if canonical_digest(body) != record["record_digest"]:
        raise ALRAssuranceContractError("record digest mismatch")
    return True
