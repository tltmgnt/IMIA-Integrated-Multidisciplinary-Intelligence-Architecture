from __future__ import annotations

import ssl

from imia.w27_31_host_circuit_breaker import (
    HostCircuitBreaker,
    acquire_evidence_batch_with_circuit_breaker,
)


class _Clock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


class _Response:
    status = 200
    headers = [("Content-Type", "text/plain"), ("Content-Length", "8")]

    def __init__(self):
        self._body = b"evidence"
        self._offset = 0

    def getheaders(self):
        return self.headers

    def read(self, size):
        chunk = self._body[self._offset:self._offset + size]
        self._offset += len(chunk)
        return chunk


class _Connection:
    def __init__(self, *, tls_error=False):
        self._tls_error = tls_error

    def request(self, *args, **kwargs):
        pass

    def getresponse(self):
        if self._tls_error:
            raise ssl.SSLError("deterministic test certificate failure")
        return _Response()

    def close(self):
        pass


def test_wrapper_neutral_tls_failure_releases_half_open_probe_for_recovery():
    host = "evidence.example.org"
    clock = _Clock()
    breaker = HostCircuitBreaker(
        failure_threshold=1,
        reset_timeout_seconds=10,
        monotonic=clock,
    )
    breaker.record_failure(host, generation=0)
    assert breaker.snapshot()["hosts"][host]["state"] == "OPEN"

    clock.now += 10
    calls = []

    def tls_factory(requested_host, pin, timeout):
        calls.append("tls")
        return _Connection(tls_error=True)

    common = {
        "requests": [{
            "evidence_ref": "paper-1",
            "requested_url": f"https://{host}/paper.txt",
            "resolved_addresses": ["8.8.8.8"],
        }],
        "allowed_hosts": [host],
        "circuit_breaker": breaker,
        "maximum_attempts": 1,
        "sleep": lambda _: None,
    }

    failed = acquire_evidence_batch_with_circuit_breaker(
        **common,
        connection_factory=tls_factory,
    )
    assert failed["valid"] is False
    half_open = failed["circuit_breaker"]["hosts"][host]
    assert half_open["state"] == "HALF_OPEN"
    assert half_open["cooldown_remaining_seconds"] == 0

    def success_factory(requested_host, pin, timeout):
        calls.append("success")
        return _Connection()

    recovered = acquire_evidence_batch_with_circuit_breaker(
        **common,
        connection_factory=success_factory,
    )
    assert recovered["valid"] is True
    assert recovered["circuit_breaker"]["hosts"][host]["state"] == "CLOSED"
    assert calls == ["tls", "success"]
