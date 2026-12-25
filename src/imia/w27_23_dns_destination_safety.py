"""W27.23 SSRF-resistant DNS destination preflight for evidence acquisition.

This module validates caller-supplied DNS answers. It performs no DNS lookup or
network I/O. A transport must connect to one of the returned pinned addresses
without resolving the hostname again, while retaining the original hostname
for TLS SNI and certificate validation.
"""
from __future__ import annotations

import ipaddress
from collections.abc import Sequence
from typing import Any
from urllib.parse import urlsplit

DNS_DESTINATION_SCHEMA = "imia.w27-23-dns-destination-safety.v1"
DEFAULT_MAXIMUM_ADDRESSES = 16


def authorize_evidence_destination(
    *,
    requested_url: str,
    allowed_hosts: Sequence[str],
    resolved_addresses: Sequence[str],
    maximum_addresses: int = DEFAULT_MAXIMUM_ADDRESSES,
) -> dict[str, Any]:
    """Authorize a single HTTPS destination using an explicit DNS answer set.

    Every answer must be a unique, globally routable IP literal. Mixed public
    and non-public answers are rejected as a whole. The returned address list
    is a connection pin, not permission to perform a second DNS resolution.
    """
    error = _validate_sequence(allowed_hosts, "allowed_hosts")
    if error:
        return _rejected(error)
    error = _validate_sequence(resolved_addresses, "resolved_addresses")
    if error:
        return _rejected(error)
    if not allowed_hosts or any(not isinstance(host, str) or not host.strip() for host in allowed_hosts):
        return _rejected("allowed_hosts must contain non-empty host names")
    normalized_hosts = [host.strip().lower().rstrip(".") for host in allowed_hosts]
    if len(set(normalized_hosts)) != len(normalized_hosts):
        return _rejected("allowed_hosts must not contain duplicates")
    if isinstance(maximum_addresses, bool) or not isinstance(maximum_addresses, int) or maximum_addresses < 1:
        return _rejected("maximum_addresses must be a positive integer")
    if not resolved_addresses:
        return _rejected("DNS answer set must not be empty")
    if len(resolved_addresses) > maximum_addresses:
        return _rejected("DNS answer set exceeds maximum_addresses")

    if not isinstance(requested_url, str) or not requested_url.strip():
        return _rejected("requested_url must be a non-empty HTTPS URL")
    try:
        parsed = urlsplit(requested_url)
        port = parsed.port
    except ValueError:
        return _rejected("requested_url is malformed")
    host = parsed.hostname.lower().rstrip(".") if parsed.hostname else ""
    if parsed.scheme.lower() != "https" or not host:
        return _rejected("requested_url must use HTTPS and include a host")
    if host not in set(normalized_hosts):
        return _rejected("requested_url host is not allow-listed")
    if parsed.username is not None or parsed.password is not None:
        return _rejected("URL credentials are prohibited")
    if port not in (None, 443):
        return _rejected("URL port must be 443")
    if parsed.fragment:
        return _rejected("URL fragments are prohibited")

    parsed_addresses: set[str] = set()
    for value in resolved_addresses:
        if not isinstance(value, str) or not value.strip():
            return _rejected("each DNS answer must be an IP address string")
        try:
            address = ipaddress.ip_address(value.strip())
        except ValueError:
            return _rejected("DNS answer is not a valid IP address")
        # Python's ipaddress.is_global has classified some multicast ranges as
        # global in supported runtimes; reject special-use categories explicitly.
        if (
            not address.is_global
            or address.is_multicast
            or address.is_reserved
            or address.is_unspecified
            or address.is_loopback
            or address.is_link_local
            or address.is_private
            or (isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None)
        ):
            return _rejected("DNS answer includes a non-global or special-purpose address")
        canonical = address.compressed
        if canonical in parsed_addresses:
            return _rejected("DNS answer set contains duplicate addresses")
        parsed_addresses.add(canonical)

    pinned = sorted(parsed_addresses, key=lambda item: (ipaddress.ip_address(item).version, int(ipaddress.ip_address(item))))
    return {
        "schema": DNS_DESTINATION_SCHEMA,
        "valid": True,
        "authorized": True,
        "host": host,
        "port": 443,
        "pinned_addresses": pinned,
        "address_count": len(pinned),
        "dns_lookup_performed": False,
        "network_access_performed": False,
        "transport_connection_performed": False,
        "connection_must_use_pinned_address": True,
        "tls_must_validate_original_hostname": True,
        "dns_answer_authenticity_established": False,
        "source_authenticity_established": False,
        "tls_handshake_independently_verified": False,
        "trusted_time_established": False,
    }


def _validate_sequence(value: Any, name: str) -> str | None:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        return f"{name} must be a sequence"
    return None


def _rejected(error: str) -> dict[str, Any]:
    return {
        "schema": DNS_DESTINATION_SCHEMA,
        "valid": False,
        "authorized": False,
        "host": None,
        "port": None,
        "pinned_addresses": [],
        "address_count": 0,
        "errors": [error],
        "dns_lookup_performed": False,
        "network_access_performed": False,
        "transport_connection_performed": False,
        "connection_must_use_pinned_address": False,
        "tls_must_validate_original_hostname": False,
        "dns_answer_authenticity_established": False,
        "source_authenticity_established": False,
        "tls_handshake_independently_verified": False,
        "trusted_time_established": False,
    }
