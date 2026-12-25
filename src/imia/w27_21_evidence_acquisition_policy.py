"""W27.21 policy gate for caller-executed evidence acquisition receipts.

This module never performs network I/O. It validates caller-supplied acquisition
receipts and bytes against a strict HTTPS host/content/size policy.
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping, Sequence
from typing import Any
from urllib.parse import urlsplit

ACQUISITION_POLICY_SCHEMA = "imia.w27-21-evidence-acquisition-policy.v1"
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def validate_evidence_acquisition(
    *,
    acquisition_records: Sequence[Mapping[str, Any]],
    allowed_hosts: Sequence[str],
    allowed_content_types: Sequence[str] = ("application/pdf", "application/json", "text/plain"),
    maximum_artifact_bytes: int = 10_000_000,
) -> dict[str, Any]:
    """Validate acquisition receipts without claiming to authenticate their source.

    Each record supplies evidence_ref, requested_url, final_url, http_status,
    redirect_count, tls_verified, content_type, content_length, content,
    expected_sha256, and acquired_at. The acquisition adapter is responsible
    for fetching bytes; this function only checks the supplied receipt.
    """
    if not isinstance(acquisition_records, Sequence) or isinstance(acquisition_records, (str, bytes)):
        return _invalid("acquisition_records must be a sequence")
    if not isinstance(allowed_hosts, Sequence) or isinstance(allowed_hosts, (str, bytes)):
        return _invalid("allowed_hosts must be a sequence")
    if not allowed_hosts or any(not isinstance(host, str) or not host.strip() for host in allowed_hosts):
        return _invalid("allowed_hosts must contain non-empty host names")
    normalized_hosts = {host.strip().lower().rstrip(".") for host in allowed_hosts}
    if len(normalized_hosts) != len(allowed_hosts):
        return _invalid("allowed_hosts must not contain duplicates")
    if not isinstance(allowed_content_types, Sequence) or isinstance(allowed_content_types, (str, bytes)):
        return _invalid("allowed_content_types must be a sequence")
    content_types = {item.strip().lower() for item in allowed_content_types if isinstance(item, str) and item.strip()}
    if not content_types or len(content_types) != len(allowed_content_types):
        return _invalid("allowed_content_types must contain non-empty strings")
    if isinstance(maximum_artifact_bytes, bool) or not isinstance(maximum_artifact_bytes, int) or maximum_artifact_bytes < 1:
        return _invalid("maximum_artifact_bytes must be a positive integer")

    seen_refs: set[str] = set()
    accepted: dict[str, bytes] = {}
    results: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []
    for index, record in enumerate(acquisition_records):
        reason = _record_error(record, normalized_hosts, content_types, maximum_artifact_bytes)
        if reason is None:
            reference = record["evidence_ref"]
            if reference in seen_refs:
                reason = "duplicate evidence_ref"
            else:
                seen_refs.add(reference)
                accepted[reference] = record["content"]
                results.append({
                    "evidence_ref": reference,
                    "status": "POLICY_ACCEPTED",
                    "sha256": hashlib.sha256(record["content"]).hexdigest(),
                    "byte_count": len(record["content"]),
                    "host": urlsplit(record["requested_url"]).hostname.lower().rstrip("."),
                })
        if reason is not None:
            rejected.append({"index": str(index), "reason": reason})
            if isinstance(record, Mapping):
                reference = record.get("evidence_ref")
                if isinstance(reference, str) and reference.strip():
                    seen_refs.add(reference)

    valid = bool(acquisition_records) and not rejected and len(results) == len(acquisition_records)
    if not acquisition_records:
        rejected.append({"index": "-1", "reason": "acquisition_records must not be empty"})
    if not valid:
        # Batch acceptance is atomic: no bytes escape when any record fails.
        accepted.clear()
    return {
        "schema": ACQUISITION_POLICY_SCHEMA,
        "valid": valid,
        "accepted": valid,
        "accepted_artifact_count": len(accepted),
        "accepted_artifacts": accepted,
        "artifact_results": results,
        "rejected_records": rejected,
        "network_access_performed": False,
        "source_authenticity_established": False,
        "tls_handshake_independently_verified": False,
        "acquisition_timestamp_trusted": False,
        "content_truth_or_relevance_established": False,
    }


def _record_error(
    record: Any,
    allowed_hosts: set[str],
    allowed_content_types: set[str],
    maximum_artifact_bytes: int,
) -> str | None:
    if not isinstance(record, Mapping):
        return "record must be a mapping"
    required = (
        "evidence_ref", "requested_url", "final_url", "http_status",
        "redirect_count", "tls_verified", "content_type", "content_length",
        "content", "expected_sha256", "acquired_at",
    )
    if any(key not in record for key in required):
        return "missing required acquisition field"
    reference = record["evidence_ref"]
    if not isinstance(reference, str) or not reference.strip():
        return "evidence_ref must be a non-empty string"
    requested = _parse_url(record["requested_url"], allowed_hosts)
    if isinstance(requested, str):
        return requested
    final = _parse_url(record["final_url"], allowed_hosts)
    if isinstance(final, str):
        return final
    if record["final_url"] != record["requested_url"]:
        return "final_url must exactly equal requested_url; redirects are not accepted"
    if isinstance(record["redirect_count"], bool) or record["redirect_count"] != 0:
        return "redirect_count must be zero"
    if isinstance(record["http_status"], bool) or record["http_status"] != 200:
        return "http_status must be 200"
    if record["tls_verified"] is not True:
        return "tls_verified must be true"
    content_type = record["content_type"]
    if not isinstance(content_type, str) or content_type.split(";", 1)[0].strip().lower() not in allowed_content_types:
        return "content_type is not allow-listed"
    content = record["content"]
    if not isinstance(content, bytes):
        return "content must be bytes"
    declared_length = record["content_length"]
    if isinstance(declared_length, bool) or not isinstance(declared_length, int) or declared_length != len(content):
        return "content_length must equal supplied byte length"
    if len(content) > maximum_artifact_bytes:
        return "artifact exceeds maximum_artifact_bytes"
    digest = record["expected_sha256"]
    if not isinstance(digest, str) or not _SHA256_RE.fullmatch(digest):
        return "expected_sha256 must be lowercase SHA-256 hex"
    if hashlib.sha256(content).hexdigest() != digest:
        return "supplied content does not match expected_sha256"
    if not isinstance(record["acquired_at"], str) or not record["acquired_at"].strip():
        return "acquired_at must be a non-empty timestamp string"
    return None


def _parse_url(value: Any, allowed_hosts: set[str]) -> Any:
    if not isinstance(value, str) or not value.strip():
        return "URL must be a non-empty string"
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        return "URL is malformed"
    host = parsed.hostname.lower().rstrip(".") if parsed.hostname else ""
    if parsed.scheme.lower() != "https" or not host:
        return "URL must use HTTPS and include a host"
    if host not in allowed_hosts:
        return "URL host is not allow-listed"
    if parsed.username is not None or parsed.password is not None:
        return "URL credentials are prohibited"
    if port not in (None, 443):
        return "URL port must be 443"
    if parsed.fragment:
        return "URL fragments are prohibited"
    return parsed


def _invalid(error: str) -> dict[str, Any]:
    return {
        "schema": ACQUISITION_POLICY_SCHEMA,
        "valid": False,
        "accepted": False,
        "accepted_artifact_count": 0,
        "accepted_artifacts": {},
        "artifact_results": [],
        "rejected_records": [{"index": "-1", "reason": error}],
        "network_access_performed": False,
        "source_authenticity_established": False,
        "tls_handshake_independently_verified": False,
        "acquisition_timestamp_trusted": False,
        "content_truth_or_relevance_established": False,
    }
