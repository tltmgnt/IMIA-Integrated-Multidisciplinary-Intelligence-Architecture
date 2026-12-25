from __future__ import annotations

from imia.w27_31_host_circuit_breaker import (
    HostCircuitBreaker,
    acquire_evidence_batch_with_circuit_breaker,
)


class _Clock:
    def __init__(self):
        self.now = 410.0

    def __call__(self):
        return self.now


class _Response:
    def __init__(self, status):
        self.status = status
        self.headers = [("Content-Type", "text/plain"), ("Content-Length", "8")]
        self._body = b"evidence"
        self._offset = 0

    def getheaders(self):
        return self.headers

    def read(self, size):
        chunk = self._body[self._offset:self._offset + size]
        self._offset += len(chunk)
        return chunk


class _Connection:
    def __init__(self, status):
        self._response = _Response(status)

    def request(self, *args, **kwargs):
        pass

    def getresponse(self):
        return self._response

    def close(self):
        pass


def test_half_open_nonretryable_http_status_releases_probe_for_recovery():
    host = "evidence.example.org"
    clock = _Clock()
    breaker = HostCircuitBreaker(
        failure_threshold=1,
        reset_timeout_seconds=13,
        monotonic=clock,
    )
    breaker.record_failure(host, generation=0)
    clock.now += 13
    calls = []

    def missing_resource_factory(requested_host, pin, timeout):
        calls.append("404")
        return _Connection(404)

    common = {
        "requests": [{
            "evidence_ref": "paper-1",
            "requested_url": f"https://{host}/paper.txt",
            "resolved_addresses": ["8.8.8.8"],
        }],
        "allowed_hosts": [host],
        "circuit_breaker": breaker,
        "maximum_attempts": 3,
        "sleep": lambda _: None,
    }

    rejected = acquire_evidence_batch_with_circuit_breaker(
        **common,
        connection_factory=missing_resource_factory,
    )

    assert rejected["valid"] is False
    neutral = rejected["circuit_breaker"]["hosts"][host]
    assert neutral["state"] == "HALF_OPEN"
    assert neutral["cooldown_remaining_seconds"] == 0
    assert calls == ["404"]

    def success_factory(requested_host, pin, timeout):
        calls.append("200")
        return _Connection(200)

    recovered = acquire_evidence_batch_with_circuit_breaker(
        **common,
        connection_factory=success_factory,
    )

    assert recovered["valid"] is True
    assert recovered["circuit_breaker"]["hosts"][host]["state"] == "CLOSED"
    assert calls == ["404", "200"]
