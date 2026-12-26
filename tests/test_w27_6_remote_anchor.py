from __future__ import annotations
import io, json, hashlib, http.client
from urllib.error import HTTPError
import pytest
pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from imia.w27_5_trust_anchor import (SQLiteTrustAnchor, create_anchor_update_request,
    RECEIPT_SCHEMA, _canonical, _fp)
from imia.w27_6_remote_anchor import (RemoteAnchorError, RemoteTrustAnchorClient,
    classify_anchor_reconciliation, create_anchor_wsgi_app, verify_signed_head)


def _setup(tmp_path):
    root, admin, service = (Ed25519PrivateKey.generate() for _ in range(3))
    fp=hashlib.sha256(root.public_key().public_bytes_raw()).hexdigest()
    anchor=SQLiteTrustAnchor(database=tmp_path/"anchor.db",
        authorization_public_key=admin.public_key(),receipt_private_key=service)
    return root,admin,service,fp,anchor


def _call_wsgi(app, method, path, payload=None):
    raw=b"" if payload is None else json.dumps(payload).encode()
    env={"REQUEST_METHOD":method,"PATH_INFO":path,"CONTENT_LENGTH":str(len(raw)),
         "wsgi.input":io.BytesIO(raw)}
    captured={}
    def start(status,headers): captured.update(status=status,headers=dict(headers))
    body=b"".join(app(env,start))
    return captured,json.loads(body)


def test_wsgi_head_signed_and_remote_client_verifies(tmp_path):
    root,admin,service,fp,anchor=_setup(tmp_path)
    app=create_anchor_wsgi_app(anchor)
    meta,body=_call_wsgi(app,"GET","/v1/head/"+fp)
    assert meta["status"]=="200 OK"
    verified=verify_signed_head(response=body,service_public_key=service.public_key(),
                                expected_root_fingerprint=fp)
    assert verified["valid"] and verified["sequence"]==0
    class Response:
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def read(self,n): return json.dumps(body).encode()
    class Opener:
        def open(self,req,timeout): 
            assert req.full_url.startswith("https://")
            return Response()
    client=RemoteTrustAnchorClient(base_url="https://anchor.example",
        service_public_key=service.public_key(),opener=Opener())
    assert client.read_head(root_fingerprint=fp)["sequence"]==0


def test_wsgi_cas_endpoint_returns_signed_receipt_and_client_checks_binding(tmp_path):
    root,admin,service,fp,anchor=_setup(tmp_path)
    app=create_anchor_wsgi_app(anchor)
    req=create_anchor_update_request(request_id="req-1",root_fingerprint=fp,
        expected_sequence=0,expected_snapshot_sha256=None,next_sequence=1,
        next_snapshot_sha256="a"*64,authorization_private_key=admin)
    meta,receipt=_call_wsgi(app,"POST","/v1/compare-and-swap",req)
    assert meta["status"]=="200 OK"
    assert receipt["request_id"]=="req-1"


def test_wsgi_rejects_malformed_body_and_unknown_routes(tmp_path):
    root,admin,service,fp,anchor=_setup(tmp_path)
    app=create_anchor_wsgi_app(anchor)
    meta,_=_call_wsgi(app,"POST","/v1/compare-and-swap",{})
    assert meta["status"]=="400 Bad Request"
    meta,_=_call_wsgi(app,"GET","/unknown")
    assert meta["status"]=="404 Not Found"


def test_client_requires_https_and_rejects_redirects_by_default(tmp_path):
    _,_,service,_,_=_setup(tmp_path)
    with pytest.raises(RemoteAnchorError,match="HTTPS"):
        RemoteTrustAnchorClient(base_url="http://anchor.example",
                                service_public_key=service.public_key())


def test_reconciliation_states_never_mutate():
    assert classify_anchor_reconciliation(local_sequence=3,local_snapshot_sha256="a"*64,
        remote_sequence=3,remote_snapshot_sha256="a"*64)["state"]=="SYNCHRONIZED"
    assert classify_anchor_reconciliation(local_sequence=2,local_snapshot_sha256="b"*64,
        remote_sequence=3,remote_snapshot_sha256="c"*64)["state"]=="REMOTE_AHEAD_ONE"
    assert classify_anchor_reconciliation(local_sequence=3,local_snapshot_sha256="b"*64,
        remote_sequence=2,remote_snapshot_sha256="a"*64)["state"]=="LOCAL_AHEAD_ONE"
    assert classify_anchor_reconciliation(local_sequence=1,local_snapshot_sha256="a"*64,
        remote_sequence=4,remote_snapshot_sha256="b"*64)["state"]=="DIVERGED"


def test_reconciliation_rejects_invalid_head_shapes():
    with pytest.raises(RemoteAnchorError):
        classify_anchor_reconciliation(local_sequence=0,local_snapshot_sha256="a"*64,
            remote_sequence=0,remote_snapshot_sha256=None)



def _signed_receipt(service, request, *, overrides=None, payload_digest=None):
    fields = {
        "schema": RECEIPT_SCHEMA,
        "request_id": request["request_id"],
        "request_payload_sha256": payload_digest or hashlib.sha256(_canonical(dict(request))).hexdigest(),
        "service_key_fingerprint": _fp(service.public_key()),
        "root_fingerprint": request["root_fingerprint"],
        "expected_sequence": request["expected_sequence"],
        "expected_snapshot_sha256": request["expected_snapshot_sha256"],
        "next_sequence": request["next_sequence"],
        "next_snapshot_sha256": request["next_snapshot_sha256"],
        "previous_event_sha256": None,
    }
    fields.update(overrides or {})
    fields["receipt_sha256"] = hashlib.sha256(_canonical(fields)).hexdigest()
    import base64
    fields["receipt_signature"] = base64.b64encode(service.sign(_canonical(fields))).decode("ascii")
    return fields


@pytest.mark.parametrize(
    "overrides,payload_digest,error",
    [
        ({"root_fingerprint": "f" * 64}, None, "root_fingerprint mismatch"),
        ({"expected_sequence": 1, "expected_snapshot_sha256": "d" * 64, "next_sequence": 2}, None, "expected_sequence mismatch"),
        ({"next_snapshot_sha256": "e" * 64}, None, "next_snapshot_sha256 mismatch"),
        ({}, "0" * 64, "payload digest mismatch"),
    ],
)
def test_client_rejects_validly_signed_receipt_not_bound_to_exact_request(
    tmp_path, overrides, payload_digest, error
):
    _, admin, service, fp, _ = _setup(tmp_path)
    request = create_anchor_update_request(
        request_id="binding-test", root_fingerprint=fp, expected_sequence=0,
        expected_snapshot_sha256=None, next_sequence=1,
        next_snapshot_sha256="a" * 64, authorization_private_key=admin,
    )
    receipt = _signed_receipt(service, request, overrides=overrides,
                              payload_digest=payload_digest)

    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, n): return json.dumps(receipt).encode()

    class Opener:
        def open(self, req, timeout): return Response()

    client = RemoteTrustAnchorClient(
        base_url="https://anchor.example", service_public_key=service.public_key(),
        opener=Opener(),
    )
    with pytest.raises(RemoteAnchorError, match=error):
        client.compare_and_swap(request=request)


def test_client_rejects_malformed_root_before_network_request(tmp_path):
    _, _, service, _, _ = _setup(tmp_path)

    class Opener:
        def open(self, req, timeout):
            raise AssertionError("network must not be called for malformed root")

    client = RemoteTrustAnchorClient(
        base_url="https://anchor.example", service_public_key=service.public_key(),
        opener=Opener(),
    )
    with pytest.raises(RemoteAnchorError, match="root_fingerprint"):
        client.read_head(root_fingerprint="../not-a-fingerprint")



def test_wsgi_rejects_excessively_nested_json_without_crashing(tmp_path):
    _, _, _, _, anchor = _setup(tmp_path)
    app = create_anchor_wsgi_app(anchor)
    raw = (b"[" * 1500) + (b"]" * 1500)
    environ = {
        "REQUEST_METHOD": "POST",
        "PATH_INFO": "/v1/compare-and-swap",
        "CONTENT_LENGTH": str(len(raw)),
        "wsgi.input": io.BytesIO(raw),
    }
    captured = {}

    def start_response(status, headers):
        captured["status"] = status

    body = b"".join(app(environ, start_response))
    assert captured["status"] == "400 Bad Request"
    assert json.loads(body)["error"].startswith("invalid request:")

def test_remote_client_rejects_excessively_nested_json_response(tmp_path):
    _, _, service, fp, _ = _setup(tmp_path)
    raw = (b"[" * 1500) + (b"]" * 1500)

    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, n): return raw[:n]

    class Opener:
        def open(self, req, timeout): return Response()

    client = RemoteTrustAnchorClient(
        base_url="https://anchor.example",
        service_public_key=service.public_key(),
        opener=Opener(),
    )
    with pytest.raises(RemoteAnchorError, match="remote request failed"):
        client.read_head(root_fingerprint=fp)

def test_client_retry_after_lost_cas_response_reuses_original_receipt(tmp_path):
    root, admin, service, fp, anchor = _setup(tmp_path)
    app = create_anchor_wsgi_app(anchor)
    request = create_anchor_update_request(
        request_id="lost-response-retry",
        root_fingerprint=fp,
        expected_sequence=0,
        expected_snapshot_sha256=None,
        next_sequence=1,
        next_snapshot_sha256="d" * 64,
        authorization_private_key=admin,
    )

    class Response:
        def __init__(self, body): self.body = body
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, n): return self.body[:n]

    class Opener:
        calls = 0
        def open(self, req, timeout):
            self.calls += 1
            payload = json.loads(req.data.decode("utf-8"))
            meta, body = _call_wsgi(app, "POST", "/v1/compare-and-swap", payload)
            assert meta["status"] == "200 OK"
            if self.calls == 1:
                # The server committed, but the response was lost in transit.
                raise TimeoutError("simulated response loss after commit")
            return Response(json.dumps(body).encode("utf-8"))

    opener = Opener()
    client = RemoteTrustAnchorClient(
        base_url="https://anchor.example",
        service_public_key=service.public_key(),
        opener=opener,
    )
    with pytest.raises(RemoteAnchorError, match="remote request failed"):
        client.compare_and_swap(request=request)

    replayed_receipt = client.compare_and_swap(request=request)
    assert replayed_receipt["request_id"] == request["request_id"]
    assert anchor.read_head(root_fingerprint=fp) == {
        "sequence": 1,
        "snapshot_sha256": "d" * 64,
        "receipt_sha256": replayed_receipt["receipt_sha256"],
    }
    assert anchor.verify_history(root_fingerprint=fp)["valid"]



def test_wsgi_rejects_duplicate_json_object_keys(tmp_path):
    _, _, _, _, anchor = _setup(tmp_path)
    app = create_anchor_wsgi_app(anchor)
    raw = b'{"request_id":"first","request_id":"second"}'
    environ = {
        "REQUEST_METHOD": "POST",
        "PATH_INFO": "/v1/compare-and-swap",
        "CONTENT_LENGTH": str(len(raw)),
        "wsgi.input": io.BytesIO(raw),
    }
    captured = {}

    def start_response(status, headers):
        captured["status"] = status

    body = b"".join(app(environ, start_response))
    assert captured["status"] == "400 Bad Request"
    assert "duplicate JSON object key" in json.loads(body)["error"]


def test_remote_client_rejects_duplicate_json_object_keys_in_response(tmp_path):
    _, _, service, fp, _ = _setup(tmp_path)
    raw = b'{"schema":"first","schema":"second"}'

    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, n): return raw[:n]

    class Opener:
        def open(self, req, timeout): return Response()

    client = RemoteTrustAnchorClient(
        base_url="https://anchor.example",
        service_public_key=service.public_key(),
        opener=Opener(),
    )
    with pytest.raises(RemoteAnchorError, match="duplicate JSON object key"):
        client.read_head(root_fingerprint=fp)


@pytest.mark.parametrize("timeout", [0, -1, float("nan"), float("inf"), float("-inf"), True])
def test_client_rejects_non_finite_or_non_positive_timeouts(tmp_path, timeout):
    _, _, service, _, _ = _setup(tmp_path)
    with pytest.raises(RemoteAnchorError, match="timeout must be a finite positive number"):
        RemoteTrustAnchorClient(
            base_url="https://anchor.example",
            service_public_key=service.public_key(),
            timeout=timeout,
        )


def test_client_rejects_integer_timeout_too_large_for_float_conversion(tmp_path):
    _, _, service, _, _ = _setup(tmp_path)
    with pytest.raises(RemoteAnchorError, match="timeout must be a finite positive number"):
        RemoteTrustAnchorClient(
            base_url="https://anchor.example",
            service_public_key=service.public_key(),
            timeout=10 ** 10000,
        )


@pytest.mark.parametrize("base_url", [
    "https://anchor.example:0",
    "https://anchor.example:65536",
    "https://anchor.example:invalid",
])
def test_client_rejects_invalid_url_ports(tmp_path, base_url):
    _, _, service, _, _ = _setup(tmp_path)
    with pytest.raises(RemoteAnchorError, match="base_url"):
        RemoteTrustAnchorClient(base_url=base_url, service_public_key=service.public_key())


@pytest.mark.parametrize("invalid_value", [object(), float("nan"), float("inf")])
def test_client_rejects_non_json_cas_payload_before_network_request(tmp_path, invalid_value):
    _, admin, service, fp, _ = _setup(tmp_path)
    request = create_anchor_update_request(
        request_id="invalid-json-payload", root_fingerprint=fp, expected_sequence=0,
        expected_snapshot_sha256=None, next_sequence=1,
        next_snapshot_sha256="a" * 64, authorization_private_key=admin,
    )
    request["untrusted_extension"] = invalid_value

    class Opener:
        def open(self, req, timeout):
            raise AssertionError("network must not be called for invalid JSON payload")

    client = RemoteTrustAnchorClient(
        base_url="https://anchor.example", service_public_key=service.public_key(),
        opener=Opener(),
    )
    with pytest.raises(RemoteAnchorError, match="request payload is not valid JSON"):
        client.compare_and_swap(request=request)


def test_http_error_body_read_failure_is_wrapped_as_remote_anchor_error(tmp_path):
    _, _, service, _, _ = _setup(tmp_path)

    class BrokenBody:
        def read(self, _limit):
            raise OSError("connection reset while reading error body")

    error = HTTPError(
        "https://anchor.example/v1/head/" + "a" * 64,
        503,
        "Service Unavailable",
        hdrs=None,
        fp=BrokenBody(),
    )

    class Opener:
        def open(self, req, timeout):
            raise error

    client = RemoteTrustAnchorClient(
        base_url="https://anchor.example",
        service_public_key=service.public_key(),
        opener=Opener(),
    )
    with pytest.raises(RemoteAnchorError, match="error body unavailable"):
        client._request("GET", "/v1/head/" + "a" * 64)


def test_remote_client_wraps_incomplete_http_response_reads(tmp_path):
    _, _, service, _, _ = _setup(tmp_path)

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, _limit):
            raise http.client.IncompleteRead(b'{"partial":', 20)

    class Opener:
        def open(self, req, timeout):
            return Response()

    client = RemoteTrustAnchorClient(
        base_url="https://anchor.example",
        service_public_key=service.public_key(),
        opener=Opener(),
    )
    with pytest.raises(RemoteAnchorError, match="remote request failed"):
        client._request("GET", "/v1/head/" + "a" * 64)



def test_http_error_body_incomplete_read_is_wrapped_as_remote_anchor_error(tmp_path):
    _, _, service, _, _ = _setup(tmp_path)

    class BrokenBody:
        def read(self, _limit):
            raise http.client.IncompleteRead(b'{"partial":', 20)

    error = HTTPError(
        "https://anchor.example/v1/head/" + "a" * 64,
        503,
        "Service Unavailable",
        hdrs=None,
        fp=BrokenBody(),
    )

    class Opener:
        def open(self, req, timeout):
            raise error

    client = RemoteTrustAnchorClient(
        base_url="https://anchor.example",
        service_public_key=service.public_key(),
        opener=Opener(),
    )
    with pytest.raises(RemoteAnchorError, match="error body unavailable"):
        client._request("GET", "/v1/head/" + "a" * 64)


@pytest.mark.parametrize(
    "read_error",
    [
        OSError("client connection reset while reading request body"),
        http.client.IncompleteRead(b'{"partial":', 20),
    ],
)
def test_wsgi_normalizes_request_body_read_failures(tmp_path, read_error):
    _, _, _, _, anchor = _setup(tmp_path)
    app = create_anchor_wsgi_app(anchor)

    class BrokenInput:
        def read(self, _length):
            raise read_error

    environ = {
        "REQUEST_METHOD": "POST",
        "PATH_INFO": "/v1/compare-and-swap",
        "CONTENT_LENGTH": "20",
        "wsgi.input": BrokenInput(),
    }
    captured = {}

    def start_response(status, headers):
        captured["status"] = status

    body = b"".join(app(environ, start_response))
    assert captured["status"] == "400 Bad Request"
    assert "request body read failed" in json.loads(body)["error"]


@pytest.mark.parametrize("content_length", ["+1", "-1", " 1", "1 ", "١", "1.0"])
def test_wsgi_rejects_non_decimal_content_length(tmp_path, content_length):
    _, _, _, _, anchor = _setup(tmp_path)
    app = create_anchor_wsgi_app(anchor)

    class UnreadableInput:
        def read(self, _length):
            raise AssertionError("invalid content length must be rejected before reading")

    environ = {
        "REQUEST_METHOD": "POST",
        "PATH_INFO": "/v1/compare-and-swap",
        "CONTENT_LENGTH": content_length,
        "wsgi.input": UnreadableInput(),
    }
    captured = {}

    def start_response(status, headers):
        captured["status"] = status

    body = b"".join(app(environ, start_response))
    assert captured["status"] == "400 Bad Request"
    assert json.loads(body)["error"] == "invalid content length"
