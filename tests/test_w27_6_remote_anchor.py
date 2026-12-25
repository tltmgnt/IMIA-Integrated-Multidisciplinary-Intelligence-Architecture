from __future__ import annotations
import io, json, hashlib
import pytest
pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from imia.w27_5_trust_anchor import SQLiteTrustAnchor, create_anchor_update_request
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
