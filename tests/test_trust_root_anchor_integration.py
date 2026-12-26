"""End-to-end W9.1f tests against the W27.5 SQLite anchor and W27.6 WSGI API.

These tests use ephemeral keys and local temporary databases only. They validate
software integration, not independent administration or production deployment.
"""
from __future__ import annotations

import hashlib
import io
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.trust_root_anchor_bridge import (
    TrustRootAnchorBridgeError,
    prepare_trust_root_anchor_update,
    submit_trust_root_anchor_update,
    verify_trust_root_anchor_receipt,
)
from imia.w27_5_trust_anchor import SQLiteTrustAnchor
from imia.w27_6_remote_anchor import (
    RemoteTrustAnchorClient,
    create_anchor_wsgi_app,
)


def _snapshot(event_count: int, head: str) -> dict:
    return {
        "schema": "imia.durable-trust-root-snapshot.v1",
        "store_id": "integration-store",
        "event_count": event_count,
        "head_digest": head,
        "registry": {"records": []},
        "external_signature": None,
        "external_anchor_required": True,
    }


class _Response:
    def __init__(self, body: bytes):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self, limit: int):
        return self.body[:limit]


class _WSGIOpener:
    """Adapt urllib requests to the real WSGI app without opening a socket."""

    def __init__(self, app):
        self.app = app
        self.drop_after_first_post = False
        self.posts = 0

    def open(self, request: Request, timeout: float):
        del timeout
        from urllib.parse import urlsplit

        parsed = urlsplit(request.full_url)
        payload = request.data or b""
        environ = {
            "REQUEST_METHOD": request.method,
            "PATH_INFO": parsed.path,
            "CONTENT_LENGTH": str(len(payload)),
            "wsgi.input": io.BytesIO(payload),
        }
        captured = {}

        def start_response(status, headers):
            captured["status"] = status
            captured["headers"] = dict(headers)

        body = b"".join(self.app(environ, start_response))
        if request.method == "POST":
            self.posts += 1
            if self.drop_after_first_post:
                self.drop_after_first_post = False
                # The server has committed, but the client sees a lost response.
                raise URLError("simulated response loss after server commit")
        code = int(captured["status"].split()[0])
        if code >= 400:
            raise HTTPError(request.full_url, code, captured["status"], None, io.BytesIO(body))
        return _Response(body)


def _system(tmp_path):
    authorization = Ed25519PrivateKey.generate()
    service = Ed25519PrivateKey.generate()
    anchor = SQLiteTrustAnchor(
        database=tmp_path / "remote-anchor.sqlite",
        authorization_public_key=authorization.public_key(),
        receipt_private_key=service,
    )
    app = create_anchor_wsgi_app(anchor)
    opener = _WSGIOpener(app)
    client = RemoteTrustAnchorClient(
        base_url="https://local-anchor.test",
        service_public_key=service.public_key(),
        opener=opener,
    )
    return authorization, service, anchor, client, opener


def _prepare(snapshot, request_id, sequence, prior_digest, authorization):
    return prepare_trust_root_anchor_update(
        snapshot=snapshot,
        request_id=request_id,
        expected_anchor_sequence=sequence,
        expected_snapshot_sha256=prior_digest,
        authorization_private_key=authorization,
    )


def test_remote_anchor_enrollment_and_checkpoint_advancement(tmp_path):
    authorization, service, anchor, client, _ = _system(tmp_path)
    snapshot1 = _snapshot(1, hashlib.sha256(b"event-1").hexdigest())
    prepared1 = _prepare(snapshot1, "checkpoint-1", 0, None, authorization)

    genesis = client.read_head(root_fingerprint=prepared1["anchor_domain_fingerprint"])
    assert genesis["valid"] is True
    assert genesis["sequence"] == 0
    submitted1 = submit_trust_root_anchor_update(client=client, prepared_update=prepared1)
    verified1 = verify_trust_root_anchor_receipt(
        receipt=submitted1["receipt"],
        receipt_public_key=service.public_key(),
        prepared_update=prepared1,
    )
    assert verified1["valid"] is True
    assert verified1["anchor_sequence"] == 1

    snapshot2 = _snapshot(2, hashlib.sha256(b"event-2").hexdigest())
    prepared2 = _prepare(
        snapshot2, "checkpoint-2", 1, prepared1["snapshot_sha256"], authorization
    )
    submitted2 = submit_trust_root_anchor_update(client=client, prepared_update=prepared2)
    assert verify_trust_root_anchor_receipt(
        receipt=submitted2["receipt"],
        receipt_public_key=service.public_key(),
        prepared_update=prepared2,
    )["valid"] is True
    head = client.read_head(root_fingerprint=prepared2["anchor_domain_fingerprint"])
    assert head["sequence"] == 2
    assert head["snapshot_sha256"] == prepared2["snapshot_sha256"]
    history = anchor.verify_history(root_fingerprint=prepared2["anchor_domain_fingerprint"])
    assert history["valid"] is True
    assert history["event_count"] == 2


def test_exact_request_retry_is_idempotent_after_ambiguous_response_loss(tmp_path):
    authorization, service, anchor, client, opener = _system(tmp_path)
    snapshot = _snapshot(4, hashlib.sha256(b"event-4").hexdigest())
    prepared = _prepare(snapshot, "stable-request-id", 0, None, authorization)
    opener.drop_after_first_post = True

    with pytest.raises(TrustRootAnchorBridgeError, match="same request_id"):
        submit_trust_root_anchor_update(client=client, prepared_update=prepared)

    # The first POST committed before its response was lost. Re-submit the
    # byte-equivalent signed request; W27.5 must return the original receipt.
    retry = submit_trust_root_anchor_update(client=client, prepared_update=prepared)
    assert retry["receipt"]["request_id"] == "stable-request-id"
    assert client.read_head(
        root_fingerprint=prepared["anchor_domain_fingerprint"]
    )["sequence"] == 1
    assert anchor.verify_history(
        root_fingerprint=prepared["anchor_domain_fingerprint"]
    )["event_count"] == 1
    assert opener.posts == 2
    assert verify_trust_root_anchor_receipt(
        receipt=retry["receipt"],
        receipt_public_key=service.public_key(),
        prepared_update=prepared,
    )["valid"] is True


def test_stale_checkpoint_and_tampered_receipt_fail_closed(tmp_path):
    authorization, service, anchor, client, _ = _system(tmp_path)
    snapshot = _snapshot(1, hashlib.sha256(b"event-1").hexdigest())
    prepared = _prepare(snapshot, "winner", 0, None, authorization)
    accepted = submit_trust_root_anchor_update(client=client, prepared_update=prepared)

    stale = _prepare(
        _snapshot(2, hashlib.sha256(b"event-2").hexdigest()),
        "stale-writer", 0, None, authorization,
    )
    with pytest.raises(TrustRootAnchorBridgeError, match="same request_id"):
        submit_trust_root_anchor_update(client=client, prepared_update=stale)

    tampered = dict(accepted["receipt"])
    tampered["next_snapshot_sha256"] = "f" * 64
    result = verify_trust_root_anchor_receipt(
        receipt=tampered,
        receipt_public_key=service.public_key(),
        prepared_update=prepared,
    )
    assert result["valid"] is False
    assert result["errors"]
    assert anchor.verify_history(
        root_fingerprint=prepared["anchor_domain_fingerprint"]
    )["head_sequence"] == 1
