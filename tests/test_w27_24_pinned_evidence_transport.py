from __future__ import annotations
import hashlib
from imia.w27_24_pinned_evidence_transport import acquire_evidence_batch

class FakeResponse:
    status = 200
    def __init__(self, body=b"evidence", headers=None):
        self.body, self.offset = body, 0
        self.headers = headers or [("Content-Type", "text/plain; charset=utf-8"), ("Content-Length", str(len(body)))]
    def getheaders(self): return self.headers
    def read(self, size):
        chunk = self.body[self.offset:self.offset + size]
        self.offset += len(chunk)
        return chunk

class FakeConnection:
    def __init__(self, host, pin, timeout, response=None, calls=None):
        self.host, self.pin, self.timeout = host, pin, timeout
        self.response, self.calls = response or FakeResponse(), calls if calls is not None else []
    def request(self, method, path, headers):
        self.calls.append((method, path, headers, self.host, self.pin))
        assert method == "GET" and headers["Host"] == self.host
    def getresponse(self): return self.response
    def close(self): pass

def req(**overrides):
    item = {"evidence_ref": "paper-1", "requested_url": "https://evidence.example.org/paper.txt", "resolved_addresses": ["8.8.8.8"]}
    item.update(overrides)
    return item

def test_pinned_address_and_original_hostname_are_passed_to_connector():
    calls = []
    def factory(host, pin, timeout):
        calls.append((host, pin, timeout))
        return FakeConnection(host, pin, timeout)
    result = acquire_evidence_batch(requests=[req()], allowed_hosts=["evidence.example.org"], connection_factory=factory)
    assert result["valid"] is True
    assert calls == [("evidence.example.org", "8.8.8.8", 10.0)]
    record = result["acquisition_records"][0]
    assert record["content"] == b"evidence"
    assert record["expected_sha256"] == hashlib.sha256(b"evidence").hexdigest()
    assert result["audit_summary"][0]["connected_ip"] == "8.8.8.8"
    assert result["audit_summary"][0]["tls_hostname"] == "evidence.example.org"
    assert "content" not in result["audit_summary"][0]

def test_redirect_is_rejected_and_not_followed():
    calls = []
    def factory(host, pin, timeout):
        calls.append(pin)
        response = FakeResponse(headers=[("Location", "https://evil.example/x"), ("Content-Type", "text/plain")])
        response.status = 302
        return FakeConnection(host, pin, timeout, response=response)
    result = acquire_evidence_batch(requests=[req()], allowed_hosts=["evidence.example.org"], connection_factory=factory)
    assert result["valid"] is False and result["acquisition_records"] == []
    assert calls == ["8.8.8.8"]

def test_streaming_limit_applies_without_content_length():
    def factory(host, pin, timeout):
        return FakeConnection(host, pin, timeout, response=FakeResponse(b"0123456789", [("Content-Type", "text/plain")]))
    result = acquire_evidence_batch(requests=[req()], allowed_hosts=["evidence.example.org"], maximum_artifact_bytes=5, chunk_bytes=2, connection_factory=factory)
    assert result["valid"] is False and result["acquisition_records"] == []

def test_disallowed_content_type_rejected():
    def factory(host, pin, timeout):
        return FakeConnection(host, pin, timeout, response=FakeResponse(headers=[("Content-Type", "application/octet-stream")]))
    result = acquire_evidence_batch(requests=[req()], allowed_hosts=["evidence.example.org"], connection_factory=factory)
    assert result["valid"] is False

def test_batch_atomic_when_any_item_fails():
    def factory(host, pin, timeout):
        response = FakeResponse(headers=[("Content-Type", "application/octet-stream")]) if host == "bad.example.org" else FakeResponse()
        return FakeConnection(host, pin, timeout, response=response)
    result = acquire_evidence_batch(
        requests=[req(), req(evidence_ref="paper-2", requested_url="https://bad.example.org/x", resolved_addresses=["1.1.1.1"])],
        allowed_hosts=["evidence.example.org", "bad.example.org"], connection_factory=factory)
    assert result["valid"] is False
    assert result["acquisition_records"] == [] and result["audit_summary"] == []

def test_private_dns_answer_rejected_before_connector():
    calls = []
    result = acquire_evidence_batch(requests=[req(resolved_addresses=["127.0.0.1"])], allowed_hosts=["evidence.example.org"], connection_factory=lambda *a: calls.append(a))
    assert result["valid"] is False and calls == []

def test_path_and_query_preserved():
    calls = []
    def factory(host, pin, timeout): return FakeConnection(host, pin, timeout, calls=calls)
    result = acquire_evidence_batch(requests=[req(requested_url="https://evidence.example.org/a?version=2")], allowed_hosts=["evidence.example.org"], connection_factory=factory)
    assert result["valid"] is True and calls[0][1] == "/a?version=2"


def test_aggregate_batch_limit_counts_successful_artifacts():
    calls = []
    def factory(host, pin, timeout):
        calls.append(host)
        return FakeConnection(host, pin, timeout, response=FakeResponse(b"123456"))
    result = acquire_evidence_batch(
        requests=[req(), req(evidence_ref="paper-2", requested_url="https://other.example.org/paper.txt",
                            resolved_addresses=["1.1.1.1"])],
        allowed_hosts=["evidence.example.org", "other.example.org"],
        maximum_batch_bytes=10, connection_factory=factory,
    )
    assert result["valid"] is False
    assert result["acquisition_records"] == [] and result["audit_summary"] == []
    assert result["aggregate_byte_count"] == 6
    assert calls == ["evidence.example.org", "other.example.org"]


def test_aggregate_byte_count_reports_complete_successful_batch():
    result = acquire_evidence_batch(
        requests=[req(), req(evidence_ref="paper-2")],
        allowed_hosts=["evidence.example.org"], maximum_batch_bytes=20,
        connection_factory=lambda host, pin, timeout: FakeConnection(
            host, pin, timeout, response=FakeResponse(b"123456")
        ),
    )
    assert result["valid"] is True
    assert result["aggregate_byte_count"] == 12
