from __future__ import annotations

import socket

from imia.w27_31_host_circuit_breaker import (
    HostCircuitBreaker,
    acquire_evidence_batch_with_circuit_breaker,
)


class _Clock:
    def __init__(self):
        self.now = 520.0

    def __call__(self):
        return self.now


class _Response:
    status = 200
    headers = [("Content-Type", "text/plain"), ("Content-Length", "8")]

    def __init__(self, *, timeout_on_body=False):
        self._body = b"evidence"
        self._offset = 0
        self._timeout_on_body = timeout_on_body

    def getheaders(self):
        return self.headers

    def read(self, size):
        if self._timeout_on_body:
            raise socket.timeout("deterministic response-body timeout")
        chunk = self._body[self._offset:self._offset + size]
        self._offset += len(chunk)
        return chunk


class _Connection:
    def __init__(self, *, timeout_on_body=False):
        self._response = _Response(timeout_on_body=timeout_on_body)

    def request(self, *args, **kwargs):
        pass

    def getresponse(self):
        return self._response

    def close(self):
        pass


def _request(host):
    return {
        "evidence_ref": "paper-1",
        "requested_url": f"https://{host}/paper.txt",
        "resolved_addresses": ["8.8.8.8"],
    }


def test_half_open_body_timeout_reopens_circuit_instead_of_counting_headers_as_success():
    host = "evidence.example.org"
    clock = _Clock()
    breaker = HostCircuitBreaker(
        failure_threshold=1,
        reset_timeout_seconds=17,
        monotonic=clock,
    )
    breaker.record_failure(host, generation=0)
    clock.now += 17

    failed = acquire_evidence_batch_with_circuit_breaker(
        requests=[_request(host)],
        allowed_hosts=[host],
        connection_factory=lambda *_: _Connection(timeout_on_body=True),
        circuit_breaker=breaker,
        maximum_attempts=3,
        sleep=lambda _: None,
    )

    assert failed["valid"] is False
    state = failed["circuit_breaker"]["hosts"][host]
    assert state["state"] == "OPEN"
    assert state["cooldown_remaining_seconds"] == 17


def test_half_open_probe_closes_only_after_complete_body_eof():
    host = "evidence.example.org"
    clock = _Clock()
    breaker = HostCircuitBreaker(
        failure_threshold=1,
        reset_timeout_seconds=17,
        monotonic=clock,
    )
    breaker.record_failure(host, generation=0)
    clock.now += 17

    recovered = acquire_evidence_batch_with_circuit_breaker(
        requests=[_request(host)],
        allowed_hosts=[host],
        connection_factory=lambda *_: _Connection(),
        circuit_breaker=breaker,
        maximum_attempts=1,
        sleep=lambda _: None,
    )

    assert recovered["valid"] is True
    assert recovered["acquisition_records"][0]["content"] == b"evidence"
    assert recovered["circuit_breaker"]["hosts"][host]["state"] == "CLOSED"
