"""W27.6 HTTPS API and explicit reconciliation for the W27.5 trust anchor.

The WSGI application is transport-agnostic. Production MUST terminate verified
TLS at a separately administered reverse proxy/service mesh. The client only
accepts HTTPS and verifies the service's Ed25519-signed head and receipts.
"""
from __future__ import annotations
import base64, hashlib, http.client, json, math, re, ssl
from collections.abc import Mapping
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from imia.w27_5_trust_anchor import (
    TrustAnchorError, _canonical, _fp, verify_anchor_receipt,
)

HEAD_SCHEMA = "imia.w27-6-anchor-head.v1"
MAX_BODY = 65536
_HEX = re.compile(r"^[0-9a-f]{64}$")


def _reject_duplicate_json_keys(pairs):
    """Reject ambiguous JSON objects instead of silently keeping the last key."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


class RemoteAnchorError(RuntimeError):
    """Remote service, transport, response-integrity, or reconciliation failure."""


def _signed_head(*, head: Mapping[str, Any], root_fingerprint: str,
                 service_private_key: Any) -> dict[str, Any]:
    body = {"schema": HEAD_SCHEMA, "root_fingerprint": root_fingerprint,
            "sequence": head["sequence"], "snapshot_sha256": head["snapshot_sha256"],
            "receipt_sha256": head["receipt_sha256"], "service_key_fingerprint": _fp(service_private_key.public_key())}
    body["signature_base64"] = base64.b64encode(service_private_key.sign(_canonical(body))).decode("ascii")
    return body


def verify_signed_head(*, response: Mapping[str, Any], service_public_key: Any,
                       expected_root_fingerprint: str) -> dict[str, Any]:
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        if not isinstance(response, Mapping) or response.get("schema") != HEAD_SCHEMA:
            raise RemoteAnchorError("unsupported signed-head schema")
        if not isinstance(service_public_key, Ed25519PublicKey):
            raise RemoteAnchorError("service_public_key must be Ed25519")
        if response.get("service_key_fingerprint") != _fp(service_public_key):
            raise RemoteAnchorError("service signing-key fingerprint mismatch")
        if response.get("root_fingerprint") != expected_root_fingerprint:
            raise RemoteAnchorError("signed head belongs to another trust root")
        seq, digest = response.get("sequence"), response.get("snapshot_sha256")
        if isinstance(seq, bool) or not isinstance(seq, int) or seq < 0:
            raise RemoteAnchorError("signed head sequence is malformed")
        if (seq == 0 and digest is not None) or (seq > 0 and
            (not isinstance(digest, str) or not _HEX.fullmatch(digest))):
            raise RemoteAnchorError("signed head sequence/digest pair is malformed")
        receipt_digest = response.get("receipt_sha256")
        if seq == 0:
            if receipt_digest is not None: raise RemoteAnchorError("genesis head cannot have a receipt")
        elif not isinstance(receipt_digest, str) or not _HEX.fullmatch(receipt_digest):
            raise RemoteAnchorError("signed head receipt digest is malformed")
        encoded = response.get("signature_base64")
        if not isinstance(encoded, str): raise RemoteAnchorError("signed-head signature missing")
        signature = base64.b64decode(encoded, validate=True)
        unsigned = {k:v for k,v in response.items() if k != "signature_base64"}
        service_public_key.verify(signature, _canonical(unsigned))
        return {"valid": True, "sequence": seq, "snapshot_sha256": digest,
                "receipt_sha256": receipt_digest, "root_fingerprint": expected_root_fingerprint,
                "trusted_timestamp_established": False}
    except Exception as exc:
        if isinstance(exc, RemoteAnchorError): raise
        raise RemoteAnchorError(f"signed-head verification failed: {exc}") from exc


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class RemoteTrustAnchorClient:
    """HTTPS-only client with certificate verification and signed response checks."""
    def __init__(self, *, base_url: str, service_public_key: Any, timeout: float = 10.0,
                 opener: Any = None):
        if not isinstance(base_url, str) or not base_url:
            raise RemoteAnchorError("base_url must be a non-empty HTTPS URL")
        try:
            parsed = urlsplit(base_url)
            port = parsed.port
        except ValueError as exc:
            raise RemoteAnchorError(f"base_url is malformed: {exc}") from exc
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise RemoteAnchorError("base_url must be an HTTPS URL without embedded credentials")
        if port is not None and not 1 <= port <= 65535:
            raise RemoteAnchorError("base_url port must be between 1 and 65535")
        if parsed.query or parsed.fragment:
            raise RemoteAnchorError("base_url must not contain query or fragment")
        try:
            finite_timeout = math.isfinite(timeout)
        except (OverflowError, TypeError, ValueError):
            finite_timeout = False
        if (isinstance(timeout, bool) or not isinstance(timeout, (int, float))
                or not finite_timeout or timeout <= 0):
            raise RemoteAnchorError("timeout must be a finite positive number")
        self.base_url = base_url.rstrip("/")
        self.service_public_key = service_public_key
        self.timeout = timeout
        self._opener = opener or build_opener(
            _NoRedirect(), __import__("urllib.request", fromlist=["HTTPSHandler"]).HTTPSHandler(
                context=ssl.create_default_context()))

    def _request(self, method: str, path: str, payload: Mapping[str, Any] | None = None):
        try:
            data = None if payload is None else json.dumps(
                payload, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode()
        except (TypeError, ValueError, OverflowError) as exc:
            raise RemoteAnchorError(f"request payload is not valid JSON: {exc}") from exc
        headers = {"Accept": "application/json"}
        if data is not None: headers["Content-Type"] = "application/json"
        req = Request(self.base_url + path, data=data, headers=headers, method=method)
        try:
            response = self._opener.open(req, timeout=self.timeout)
            with response:
                raw = response.read(MAX_BODY + 1)
            if len(raw) > MAX_BODY: raise RemoteAnchorError("remote response exceeds size limit")
            return json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicate_json_keys)
        except HTTPError as exc:
            try:
                detail = exc.read(MAX_BODY).decode("utf-8", errors="replace")
            except (OSError, http.client.HTTPException) as body_exc:
                raise RemoteAnchorError(
                    f"remote HTTP {exc.code}: error body unavailable ({body_exc})"
                ) from exc
            if exc.code == 409: raise RemoteAnchorError("remote compare-and-swap conflict") from exc
            raise RemoteAnchorError(f"remote HTTP {exc.code}: {detail[:500]}") from exc
        except (http.client.HTTPException, URLError, TimeoutError, OSError, ValueError, RecursionError) as exc:
            raise RemoteAnchorError(f"remote request failed: {exc}") from exc

    def read_head(self, *, root_fingerprint: str) -> dict[str, Any]:
        if not isinstance(root_fingerprint, str) or not _HEX.fullmatch(root_fingerprint):
            raise RemoteAnchorError("root_fingerprint must be lowercase SHA-256")
        response = self._request("GET", "/v1/head/" + root_fingerprint)
        return verify_signed_head(response=response, service_public_key=self.service_public_key,
                                  expected_root_fingerprint=root_fingerprint)

    def compare_and_swap(self, *, request: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise RemoteAnchorError("request must be a mapping")
        request_payload = dict(request)
        receipt = self._request("POST", "/v1/compare-and-swap", request_payload)
        result = verify_anchor_receipt(receipt=receipt, receipt_public_key=self.service_public_key)
        if not result["valid"]:
            raise RemoteAnchorError("remote receipt invalid: " + "; ".join(result["errors"]))

        # A valid service signature is not sufficient: bind every security-relevant
        # receipt field to the exact request this client submitted.
        expected_fields = (
            "request_id", "root_fingerprint", "expected_sequence",
            "expected_snapshot_sha256", "next_sequence", "next_snapshot_sha256",
        )
        for field in expected_fields:
            if receipt.get(field) != request_payload.get(field):
                raise RemoteAnchorError(f"remote receipt {field} mismatch")
        expected_payload_digest = hashlib.sha256(_canonical(request_payload)).hexdigest()
        if receipt.get("request_payload_sha256") != expected_payload_digest:
            raise RemoteAnchorError("remote receipt request payload digest mismatch")
        return receipt


def create_anchor_wsgi_app(anchor: Any):
    """Create a small JSON WSGI API around a W27.5 anchor instance.

    Run behind a TLS terminator with strict authentication/rate limits. The
    signed request is application authorization; TLS protects transport.
    """
    def app(environ, start_response):
        method, path = environ.get("REQUEST_METHOD", "GET"), environ.get("PATH_INFO", "")
        try:
            if method == "GET" and path.startswith("/v1/head/"):
                root = path.removeprefix("/v1/head/")
                if not _HEX.fullmatch(root): raise TrustAnchorError("invalid root fingerprint")
                body = _signed_head(head=anchor.read_head(root_fingerprint=root),
                    root_fingerprint=root, service_private_key=anchor.receipt_private_key)
                status = "200 OK"
            elif method == "POST" and path == "/v1/compare-and-swap":
                content_length = environ.get("CONTENT_LENGTH") or "0"
                if not isinstance(content_length, str) or not re.fullmatch(r"[0-9]+", content_length):
                    raise TrustAnchorError("invalid content length")
                length = int(content_length)
                if length < 1 or length > MAX_BODY: raise TrustAnchorError("request body size invalid")
                try:
                    raw = environ["wsgi.input"].read(length)
                except (OSError, http.client.HTTPException) as exc:
                    raise TrustAnchorError(f"request body read failed: {exc}") from exc
                if len(raw) != length: raise TrustAnchorError("truncated request body")
                request = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicate_json_keys)
                if not isinstance(request, Mapping): raise TrustAnchorError("request must be a JSON object")
                body = anchor.compare_and_swap(request=request)
                status = "200 OK"
            else:
                body, status = {"error": "not found"}, "404 Not Found"
        except TrustAnchorError as exc:
            code = "409 Conflict" if "compare-and-swap conflict" in str(exc) else "400 Bad Request"
            body, status = {"error": str(exc)}, code
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError, RecursionError) as exc:
            body, status = {"error": f"invalid request: {exc}"}, "400 Bad Request"
        encoded = json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
        start_response(status, [("Content-Type", "application/json"),
                               ("Content-Length", str(len(encoded))),
                               ("Cache-Control", "no-store")])
        return [encoded]
    return app


def classify_anchor_reconciliation(*, local_sequence: int, local_snapshot_sha256: str | None,
                                    remote_sequence: int, remote_snapshot_sha256: str | None) -> dict[str, Any]:
    """Classify local/remote heads without mutating either side."""
    for label, seq, digest in (("local",local_sequence,local_snapshot_sha256),
                               ("remote",remote_sequence,remote_snapshot_sha256)):
        if isinstance(seq,bool) or not isinstance(seq,int) or seq < 0:
            raise RemoteAnchorError(f"{label} sequence must be a non-negative integer")
        if (seq == 0 and digest is not None) or (seq > 0 and
            (not isinstance(digest,str) or not _HEX.fullmatch(digest))):
            raise RemoteAnchorError(f"{label} sequence/digest pair is malformed")
    if (local_sequence,local_snapshot_sha256) == (remote_sequence,remote_snapshot_sha256):
        state, action = "SYNCHRONIZED", "continue only after verifying the remote signature"
    elif remote_sequence == local_sequence + 1:
        state, action = "REMOTE_AHEAD_ONE", "recover and verify the signed snapshot; operator-approved local reconciliation required"
    elif local_sequence == remote_sequence + 1:
        state, action = "LOCAL_AHEAD_ONE", "stop; inspect ambiguous anchor-update outcome and reconcile using the same request ID"
    else:
        state, action = "DIVERGED", "fail closed; operator investigation required; never reset either head automatically"
    return {"state": state, "automatic_mutation": False, "action": action,
            "scientific_truth_established": False}
