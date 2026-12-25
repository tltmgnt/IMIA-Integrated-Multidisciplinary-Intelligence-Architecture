from __future__ import annotations

import ssl

from imia.w27_27_retry_host_controls import (
    HostRequestGovernor,
    acquire_evidence_batch_with_controls,
)

class FakeResponse:
    def __init__(self, body=b"evidence", headers=None):
        self.status = 200
        self.body, self.offset = body, 0
        self.headers = headers or [("Content-Type", "text/plain"), ("Content-Length", str(len(body)))]
    def getheaders(self): return self.headers
    def read(self, size):
        chunk = self.body[self.offset:self.offset + size]
        self.offset += len(chunk)
        return chunk

class FakeConnection:
    def __init__(self, host, pin, timeout, response=None):
        self.host, self.pin, self.timeout = host, pin, timeout
        self.response = response or FakeResponse()
    def request(self, method, path, headers):
        assert method == "GET" and headers["Host"] == self.host
    def getresponse(self): return self.response
    def close(self): pass

def req(**overrides):
    item = {"evidence_ref": "paper-1", "requested_url": "https://evidence.example.org/paper.txt", "resolved_addresses": ["8.8.8.8"]}
    item.update(overrides)
    return item


def test_retries_connection_reset_with_same_pinned_ip_and_hostname():
    attempts = []
    def factory(host, pin, timeout):
        attempts.append((host, pin))
        if len(attempts) == 1:
            class Broken(FakeConnection):
                def getresponse(self):
                    raise ConnectionResetError("reset")
            return Broken(host, pin, timeout)
        return FakeConnection(host, pin, timeout, response=FakeResponse(b"ok"))
    result = acquire_evidence_batch_with_controls(
        requests=[req()], allowed_hosts=["evidence.example.org"],
        connection_factory=factory, sleep=lambda _: None,
    )
    assert result["valid"] is True
    assert attempts == [("evidence.example.org", "8.8.8.8")] * 2
    assert result["retry_policy"]["pinned_ip_reused_on_retry"] is True


def test_retries_only_selected_transient_http_statuses():
    attempts = []
    def factory(host, pin, timeout):
        attempts.append(pin)
        response = FakeResponse(b"temporary")
        response.status = 503 if len(attempts) == 1 else 200
        return FakeConnection(host, pin, timeout, response=response)
    result = acquire_evidence_batch_with_controls(
        requests=[req()], allowed_hosts=["evidence.example.org"],
        connection_factory=factory, sleep=lambda _: None,
    )
    assert result["valid"] is True
    assert len(attempts) == 2


def test_does_not_retry_redirect_or_tls_certificate_failure():
    calls = []
    def redirect_factory(host, pin, timeout):
        calls.append("redirect")
        response = FakeResponse(headers=[("Location", "https://elsewhere.invalid/"), ("Content-Type", "text/plain")])
        response.status = 302
        return FakeConnection(host, pin, timeout, response=response)
    result = acquire_evidence_batch_with_controls(
        requests=[req()], allowed_hosts=["evidence.example.org"],
        connection_factory=redirect_factory, sleep=lambda _: None,
    )
    assert result["valid"] is False and calls == ["redirect"]

    calls.clear()
    def tls_factory(*args):
        calls.append("tls")
        class TLSFailure(FakeConnection):
            def getresponse(self):
                raise ssl.SSLCertVerificationError("bad certificate")
        return TLSFailure(*args)
    result = acquire_evidence_batch_with_controls(
        requests=[req()], allowed_hosts=["evidence.example.org"],
        connection_factory=tls_factory, sleep=lambda _: None,
    )
    assert result["valid"] is False and calls == ["tls"]


def test_retry_attempt_limit_is_bounded():
    calls = []
    def factory(host, pin, timeout):
        calls.append(pin)
        class Broken(FakeConnection):
            def getresponse(self):
                raise ConnectionResetError("reset")
        return Broken(host, pin, timeout)
    result = acquire_evidence_batch_with_controls(
        requests=[req()], allowed_hosts=["evidence.example.org"],
        connection_factory=factory, maximum_attempts=2, sleep=lambda _: None,
    )
    assert result["valid"] is False
    assert len(calls) == 2


def test_shared_governor_enforces_per_host_attempt_budget():
    governor = HostRequestGovernor(maximum_attempts_per_host=1)
    calls = []
    def factory(host, pin, timeout):
        calls.append(pin)
        class Broken(FakeConnection):
            def getresponse(self):
                raise ConnectionResetError("reset")
        return Broken(host, pin, timeout)
    result = acquire_evidence_batch_with_controls(
        requests=[req()], allowed_hosts=["evidence.example.org"],
        connection_factory=factory, maximum_attempts=3,
        governor=governor, sleep=lambda _: None,
    )
    assert result["valid"] is False
    assert calls == ["8.8.8.8"]


def test_invalid_retry_policy_rejects_before_network():
    calls = []
    result = acquire_evidence_batch_with_controls(
        requests=[req()], allowed_hosts=["evidence.example.org"],
        connection_factory=lambda *args: calls.append(args),
        maximum_attempts=0,
    )
    assert result["valid"] is False and calls == []


def test_tls_and_redirect_failures_do_not_fail_over_to_another_pin():
    answers = ["8.8.8.8", "1.1.1.1"]
    calls = []
    def tls_factory(host, pin, timeout):
        calls.append(pin)
        class TLSFailure(FakeConnection):
            def getresponse(self):
                raise ssl.SSLCertVerificationError("certificate mismatch")
        return TLSFailure(host, pin, timeout)
    result = acquire_evidence_batch_with_controls(
        requests=[req(resolved_addresses=answers)], allowed_hosts=["evidence.example.org"],
        connection_factory=tls_factory, sleep=lambda _: None,
    )
    assert result["valid"] is False and len(calls) == 1 and calls[0] in answers

    calls.clear()
    def redirect_factory(host, pin, timeout):
        calls.append(pin)
        response = FakeResponse(headers=[("Location", "https://other.invalid/"), ("Content-Type", "text/plain")])
        response.status = 302
        return FakeConnection(host, pin, timeout, response)
    result = acquire_evidence_batch_with_controls(
        requests=[req(resolved_addresses=answers)], allowed_hosts=["evidence.example.org"],
        connection_factory=redirect_factory, sleep=lambda _: None,
    )
    assert result["valid"] is False and len(calls) == 1 and calls[0] in answers


def test_numeric_retry_after_is_honored_within_configured_cap():
    calls, sleeps = [], []

    def factory(host, pin, timeout):
        calls.append(pin)
        response = FakeResponse(headers=[
            ("Content-Type", "text/plain"),
            ("Content-Length", "8"),
            ("Retry-After", "0.5" if len(calls) == 1 else "0"),
        ])
        response.status = 429 if len(calls) == 1 else 200
        return FakeConnection(host, pin, timeout, response=response)

    result = acquire_evidence_batch_with_controls(
        requests=[req()], allowed_hosts=["evidence.example.org"],
        connection_factory=factory, initial_backoff_seconds=0.1,
        maximum_backoff_seconds=1.0, sleep=sleeps.append,
    )
    assert result["valid"] is True, result["rejected_requests"]
    assert len(calls) == 2
    assert sleeps == [0.5]


def test_retry_after_above_cap_does_not_retry_early():
    calls = []

    def factory(host, pin, timeout):
        calls.append(pin)
        response = FakeResponse(headers=[
            ("Content-Type", "text/plain"),
            ("Content-Length", "8"),
            ("Retry-After", "5"),
        ])
        response.status = 503
        return FakeConnection(host, pin, timeout, response=response)

    result = acquire_evidence_batch_with_controls(
        requests=[req()], allowed_hosts=["evidence.example.org"],
        connection_factory=factory, maximum_attempts=3,
        initial_backoff_seconds=0.1, maximum_backoff_seconds=1.0,
        sleep=lambda _: None,
    )
    assert result["valid"] is False
    assert len(calls) == 1


def test_invalid_or_http_date_retry_after_falls_back_to_bounded_exponential():
    calls, sleeps = [], []

    def factory(host, pin, timeout):
        calls.append(pin)
        response = FakeResponse(headers=[
            ("Content-Type", "text/plain"),
            ("Content-Length", "8"),
            ("Retry-After", "Wed, 21 Oct 2030 07:28:00 GMT" if len(calls) == 1 else "0"),
        ])
        response.status = 503 if len(calls) == 1 else 200
        return FakeConnection(host, pin, timeout, response=response)

    result = acquire_evidence_batch_with_controls(
        requests=[req()], allowed_hosts=["evidence.example.org"],
        connection_factory=factory, initial_backoff_seconds=0.2,
        maximum_backoff_seconds=0.5, sleep=sleeps.append,
    )
    assert result["valid"] is True, result["rejected_requests"]
    assert len(calls) == 2
    assert sleeps == [0.2]
