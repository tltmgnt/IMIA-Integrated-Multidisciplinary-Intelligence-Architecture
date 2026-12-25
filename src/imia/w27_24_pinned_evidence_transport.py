"""W27.24 bounded HTTPS evidence transport with DNS/IP pinning."""
from __future__ import annotations
import hashlib
import http.client
import ipaddress
import socket
import ssl
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any, Callable
from urllib.parse import urlsplit
from imia.w27_23_dns_destination_safety import authorize_evidence_destination

TRANSPORT_SCHEMA = "imia.w27-24-pinned-evidence-transport.v1"
DEFAULT_MAXIMUM_ARTIFACT_BYTES = 10_000_000
DEFAULT_MAXIMUM_BATCH_BYTES = 50_000_000
DEFAULT_CHUNK_BYTES = 64 * 1024
DEFAULT_TIMEOUT_SECONDS = 10.0
DEFAULT_CONTENT_TYPES = ("application/pdf", "application/json", "text/plain")

class AcquisitionInterrupted(Exception):
    """Internal fail-closed cancellation/deadline signal."""

class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """Dial a literal pin while validating TLS for the original hostname."""
    def __init__(self, hostname: str, pinned_ip: str, timeout: float):
        super().__init__(hostname, port=443, timeout=timeout, context=ssl.create_default_context())
        self._pinned_ip = pinned_ip

    def connect(self):
        if self._tunnel_host:
            raise OSError("CONNECT tunnels are prohibited")
        raw = socket.create_connection((self._pinned_ip, self.port), self.timeout, self.source_address)
        try:
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except BaseException:
            raw.close()
            raise

def _default_factory(hostname: str, pinned_ip: str, timeout: float):
    return _PinnedHTTPSConnection(hostname, pinned_ip, timeout)

def acquire_evidence_batch(
    *, requests: Sequence[Mapping[str, Any]], allowed_hosts: Sequence[str],
    maximum_artifact_bytes: int = DEFAULT_MAXIMUM_ARTIFACT_BYTES,
    maximum_batch_bytes: int = DEFAULT_MAXIMUM_BATCH_BYTES,
    allowed_content_types: Sequence[str] = DEFAULT_CONTENT_TYPES,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
    chunk_bytes: int = DEFAULT_CHUNK_BYTES,
    connection_factory: Callable[[str, str, float], Any] | None = None,
    control_check: Callable[[], str | None] | None = None,
) -> dict[str, Any]:
    """Fetch a batch using W27.23-authorized pins; any failure rejects all."""
    if not isinstance(requests, Sequence) or isinstance(requests, (str, bytes)) or not requests:
        return _reject("requests must be a non-empty sequence")
    if isinstance(maximum_artifact_bytes, bool) or not isinstance(maximum_artifact_bytes, int) or maximum_artifact_bytes < 1:
        return _reject("maximum_artifact_bytes must be a positive integer")
    if isinstance(maximum_batch_bytes, bool) or not isinstance(maximum_batch_bytes, int) or maximum_batch_bytes < 1:
        return _reject("maximum_batch_bytes must be a positive integer")
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or timeout_seconds <= 0:
        return _reject("timeout_seconds must be positive")
    if isinstance(chunk_bytes, bool) or not isinstance(chunk_bytes, int) or chunk_bytes < 1:
        return _reject("chunk_bytes must be positive")
    if not isinstance(allowed_content_types, Sequence) or isinstance(allowed_content_types, (str, bytes)):
        return _reject("allowed_content_types must be a sequence")
    media_types = {x.split(";", 1)[0].strip().lower() for x in allowed_content_types if isinstance(x, str) and x.strip()}
    if not media_types or len(media_types) != len(allowed_content_types):
        return _reject("allowed_content_types must contain non-empty strings")

    factory = connection_factory or _default_factory
    records, audit, errors, seen = [], [], [], set()
    total_acquired_bytes = 0
    interrupted = False
    for index, item in enumerate(requests):
        if control_check is not None:
            reason = control_check()
            if reason:
                errors.append({"index": str(index), "reason": reason})
                interrupted = True
                break
        if not isinstance(item, Mapping):
            errors.append({"index": str(index), "reason": "request must be a mapping"})
            continue
        ref, url, answers = item.get("evidence_ref"), item.get("requested_url"), item.get("resolved_addresses")
        if not isinstance(ref, str) or not ref.strip() or ref in seen:
            errors.append({"index": str(index), "reason": "evidence_ref missing or duplicated"})
            continue
        seen.add(ref)
        auth = authorize_evidence_destination(requested_url=url, allowed_hosts=allowed_hosts, resolved_addresses=answers)
        if not auth.get("authorized"):
            errors.append({"index": str(index), "reason": "DNS destination authorization rejected"})
            continue
        parsed = urlsplit(url)
        host = parsed.hostname.lower().rstrip(".")
        target = parsed.path or "/"
        if parsed.query:
            target += "?" + parsed.query
        success = None
        last_error = "no authorized address could be contacted"
        for pin in auth["pinned_addresses"]:
            connection = None
            response_received = False
            try:
                if control_check is not None:
                    reason = control_check()
                    if reason:
                        raise AcquisitionInterrupted(reason)
                ipaddress.ip_address(pin)
                connection = factory(host, pin, float(timeout_seconds))
                connection.request("GET", target, headers={
                    "Host": host, "Accept": ", ".join(sorted(media_types)),
                    "Accept-Encoding": "identity", "Connection": "close",
                    "User-Agent": "IMIA-W27.24-evidence-acquirer/1",
                })
                response = connection.getresponse()
                response_received = True
                if response.status != 200:
                    last_error = f"HTTP status {response.status} is not accepted"
                    # A received HTTP response is authoritative for this request.
                    # Never fail over to another pin for redirects or policy statuses.
                    break
                headers = {k.lower(): v for k, v in response.getheaders()}
                content_type = headers.get("content-type", "")
                media = content_type.split(";", 1)[0].strip().lower()
                if media not in media_types:
                    last_error = "response content type is not allow-listed"
                    break
                declared_text = headers.get("content-length")
                declared = None
                if declared_text is not None:
                    try:
                        declared = int(declared_text)
                    except (TypeError, ValueError):
                        last_error = "invalid Content-Length"
                        break
                    if declared < 0 or declared > maximum_artifact_bytes:
                        last_error = "declared response size exceeds configured limit"
                        break
                body = bytearray()
                while True:
                    if control_check is not None:
                        reason = control_check()
                        if reason:
                            raise AcquisitionInterrupted(reason)
                    chunk = response.read(chunk_bytes)
                    if not chunk:
                        break
                    body.extend(chunk)
                    if len(body) > maximum_artifact_bytes:
                        last_error = "streamed response exceeds configured per-artifact byte limit"
                        break
                    if total_acquired_bytes + len(body) > maximum_batch_bytes:
                        last_error = "streamed response exceeds configured aggregate batch byte limit"
                        break
                if len(body) > maximum_artifact_bytes:
                    break
                if total_acquired_bytes + len(body) > maximum_batch_bytes:
                    break
                if declared is not None and len(body) != declared:
                    last_error = "streamed byte count differs from Content-Length"
                    break
                # Commit bytes only after the complete response passes all checks.
                content = bytes(body)
                digest = hashlib.sha256(content).hexdigest()
                total_acquired_bytes += len(content)
                timestamp = datetime.now(timezone.utc).isoformat()
                success = {
                    "evidence_ref": ref, "requested_url": url, "final_url": url,
                    "http_status": 200, "redirect_count": 0, "tls_verified": True,
                    "content_type": content_type, "content_length": len(content),
                    "content": content, "expected_sha256": digest, "acquired_at": timestamp,
                }
                audit.append({
                    "evidence_ref": ref, "status": "TRANSPORT_ACQUIRED", "host": host,
                    "connected_ip": pin, "tls_hostname": host, "http_status": 200,
                    "content_type": media, "byte_count": len(content), "sha256": digest,
                    "redirects_followed": 0, "timestamp_source": "local_system_clock_untrusted",
                })
                break
            except AcquisitionInterrupted as exc:
                last_error = str(exc)
                interrupted = True
                break
            except ssl.SSLError:
                last_error = "TLS verification or handshake failure"
                break
            except (http.client.HTTPException, ValueError) as exc:
                last_error = f"protocol or response validation failure: {type(exc).__name__}"
                break
            except OSError as exc:
                last_error = f"transport failure: {type(exc).__name__}"
                # Once response headers arrive, a body failure must not restart
                # the artifact on another address and risk ambiguous partial data.
                if response_received:
                    break
            finally:
                if connection is not None:
                    connection.close()
        if success is None:
            errors.append({"index": str(index), "reason": last_error})
        if interrupted:
            break
        else:
            records.append(success)

    valid = not errors and len(records) == len(requests)
    if not valid:
        records, audit = [], []
    return {
        "schema": TRANSPORT_SCHEMA, "valid": valid, "accepted": valid,
        "acquisition_records": records, "audit_summary": audit,
        "aggregate_byte_count": total_acquired_bytes,
        "maximum_batch_bytes": maximum_batch_bytes,
        "rejected_requests": errors, "network_access_performed": True,
        "dns_lookup_performed": False, "connection_uses_authorized_ip_pin": True,
        "tls_certificate_hostname_validation": "original_url_hostname",
        "redirects_followed": 0, "streaming_byte_limit_enforced": True,
        "artifact_bytes_in_audit_summary": False,
        "dns_answer_authenticity_established": False, "source_identity_established": False,
        "trusted_time_established": False, "evidence_relevance_established": False,
        "scientific_truth_established": False,
        "interrupted": interrupted,
    }

def _reject(reason: str) -> dict[str, Any]:
    return {
        "schema": TRANSPORT_SCHEMA, "valid": False, "accepted": False,
        "acquisition_records": [], "audit_summary": [],
        "aggregate_byte_count": 0,
        "rejected_requests": [{"index": "-1", "reason": reason}],
        "network_access_performed": False, "dns_lookup_performed": False,
        "connection_uses_authorized_ip_pin": False,
        "tls_certificate_hostname_validation": "not_performed",
        "redirects_followed": 0, "streaming_byte_limit_enforced": False,
        "artifact_bytes_in_audit_summary": False,
        "dns_answer_authenticity_established": False, "source_identity_established": False,
        "trusted_time_established": False, "evidence_relevance_established": False,
        "scientific_truth_established": False,
    }
