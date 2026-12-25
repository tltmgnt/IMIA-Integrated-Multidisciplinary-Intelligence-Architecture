"""W27.25 aggregate-bounded transport composed with signed evidence verification."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Callable

from imia.w27_22_governed_evidence_pipeline import verify_governed_evidence_acquisition
from imia.w27_24_pinned_evidence_transport import (
    DEFAULT_MAXIMUM_BATCH_BYTES,
    DEFAULT_MAXIMUM_ARTIFACT_BYTES,
    acquire_evidence_batch,
)

GOVERNED_ACQUISITION_SCHEMA = "imia.w27-25-bounded-governed-acquisition.v1"
DEFAULT_MAXIMUM_REQUESTS = 25


def acquire_and_verify_governed_evidence(
    *,
    requests: Sequence[Mapping[str, Any]],
    witnesses: Sequence[Mapping[str, Any]],
    allowed_hosts: Sequence[str],
    maximum_requests: int = DEFAULT_MAXIMUM_REQUESTS,
    maximum_artifact_bytes: int = DEFAULT_MAXIMUM_ARTIFACT_BYTES,
    maximum_batch_bytes: int = DEFAULT_MAXIMUM_BATCH_BYTES,
    allowed_content_types: Sequence[str] = ("application/pdf", "application/json", "text/plain"),
    required_dimensions: Sequence[str] | None = None,
    minimum_distinct_operational_domains: int = 2,
    timeout_seconds: float = 10.0,
    chunk_bytes: int = 64 * 1024,
    connection_factory: Callable[[str, str, float], Any] | None = None,
) -> dict[str, Any]:
    """Acquire within request/per-artifact/aggregate limits, then verify W27.22.

    Raw artifact bytes are held only for the immediate W27.22 call and are never
    included in this function's public result. Any transport or verification
    failure is fail-closed. The transport's metadata-only audit summary is kept.
    """
    if not isinstance(requests, Sequence) or isinstance(requests, (str, bytes)):
        return _rejected("requests must be a sequence")
    if isinstance(maximum_requests, bool) or not isinstance(maximum_requests, int) or maximum_requests < 1:
        return _rejected("maximum_requests must be a positive integer")
    if len(requests) == 0 or len(requests) > maximum_requests:
        return _rejected("request count is empty or exceeds maximum_requests")
    if isinstance(maximum_batch_bytes, bool) or not isinstance(maximum_batch_bytes, int) or maximum_batch_bytes < 1:
        return _rejected("maximum_batch_bytes must be a positive integer")

    transport_args: dict[str, Any] = {
        "requests": requests,
        "allowed_hosts": allowed_hosts,
        "maximum_artifact_bytes": maximum_artifact_bytes,
        "maximum_batch_bytes": maximum_batch_bytes,
        "allowed_content_types": allowed_content_types,
        "timeout_seconds": timeout_seconds,
        "chunk_bytes": chunk_bytes,
    }
    if connection_factory is not None:
        transport_args["connection_factory"] = connection_factory
    acquired = acquire_evidence_batch(**transport_args)
    if not acquired.get("valid"):
        return {
            "schema": GOVERNED_ACQUISITION_SCHEMA,
            "valid": False,
            "accepted": False,
            "transport_valid": False,
            "verification_valid": False,
            "request_count": len(requests),
            "aggregate_byte_count": acquired.get("aggregate_byte_count", 0),
            "maximum_requests": maximum_requests,
            "maximum_batch_bytes": maximum_batch_bytes,
            "transport_rejections": acquired.get("rejected_requests", []),
            "transport_audit_summary": [],
            "verification": None,
            "artifact_bytes_returned": False,
            "network_access_performed": acquired.get("network_access_performed", False),
            "scientific_truth_established": False,
        }

    verified = verify_governed_evidence_acquisition(
        witnesses=witnesses,
        acquisition_records=acquired["acquisition_records"],
        allowed_hosts=allowed_hosts,
        allowed_content_types=allowed_content_types,
        maximum_artifact_bytes=maximum_artifact_bytes,
        required_dimensions=required_dimensions,
        minimum_distinct_operational_domains=minimum_distinct_operational_domains,
    )
    valid = bool(verified.get("valid"))
    return {
        "schema": GOVERNED_ACQUISITION_SCHEMA,
        "valid": valid,
        "accepted": valid,
        "transport_valid": True,
        "verification_valid": valid,
        "request_count": len(requests),
        "aggregate_byte_count": acquired.get("aggregate_byte_count", 0),
        "maximum_requests": maximum_requests,
        "maximum_batch_bytes": maximum_batch_bytes,
        "transport_rejections": [],
        "transport_audit_summary": acquired.get("audit_summary", []),
        "verification": verified,
        "artifact_bytes_returned": False,
        "network_access_performed": True,
        "dns_lookup_performed": False,
        "dns_answer_authenticity_established": False,
        "source_identity_established": False,
        "trusted_time_established": False,
        "operational_domain_independence_established": False,
        "scientific_truth_established": False,
    }


def _rejected(reason: str) -> dict[str, Any]:
    return {
        "schema": GOVERNED_ACQUISITION_SCHEMA,
        "valid": False,
        "accepted": False,
        "transport_valid": False,
        "verification_valid": False,
        "request_count": 0,
        "aggregate_byte_count": 0,
        "transport_rejections": [{"index": "-1", "reason": reason}],
        "transport_audit_summary": [],
        "verification": None,
        "artifact_bytes_returned": False,
        "network_access_performed": False,
        "scientific_truth_established": False,
    }
