from __future__ import annotations

from imia.w27_31_host_circuit_breaker import (
    HostCircuitBreaker,
    HostCircuitOpen,
    acquire_evidence_batch_with_circuit_breaker,
)


class Clock:
    def __init__(self):
        self.now = 100.0
    def __call__(self):
        return self.now


class Response:
    def __init__(self, status):
        self.status = status
        self.headers = [("Content-Type", "text/plain"), ("Content-Length", "8")]
        self.body = b"evidence"
        self.offset = 0
    def getheaders(self):
        return self.headers
    def read(self, size):
        chunk = self.body[self.offset:self.offset + size]
        self.offset += len(chunk)
        return chunk


class Connection:
    def __init__(self, status):
        self.response = Response(status)
    def request(self, *args, **kwargs):
        pass
    def getresponse(self):
        return self.response
    def close(self):
        pass


def request():
    return {
        "evidence_ref": "paper-1",
        "requested_url": "https://evidence.example.org/paper.txt",
        "resolved_addresses": ["8.8.8.8"],
    }


def test_opens_after_consecutive_transient_failures_and_blocks_network():
    breaker = HostCircuitBreaker(failure_threshold=2, reset_timeout_seconds=20)
    calls = []

    def failing_factory(host, pin, timeout):
        calls.append(pin)
        return Connection(503)

    first = acquire_evidence_batch_with_circuit_breaker(
        requests=[request()], allowed_hosts=["evidence.example.org"],
        connection_factory=failing_factory, circuit_breaker=breaker,
        maximum_attempts=2, sleep=lambda _: None,
    )
    assert first["valid"] is False
    assert len(calls) == 2
    assert first["circuit_breaker"]["hosts"]["evidence.example.org"]["state"] == "OPEN"

    second = acquire_evidence_batch_with_circuit_breaker(
        requests=[{**request(), "resolved_addresses": ["8.8.8.8", "1.1.1.1"]}], allowed_hosts=["evidence.example.org"],
        connection_factory=failing_factory, circuit_breaker=breaker,
        maximum_attempts=2, sleep=lambda _: None,
    )
    assert second["valid"] is False
    assert len(calls) == 2
    assert second["circuit_breaker"]["hosts"]["evidence.example.org"]["state"] == "OPEN"


def test_half_open_allows_one_probe_and_success_closes_circuit():
    clock = Clock()
    breaker = HostCircuitBreaker(
        failure_threshold=1, reset_timeout_seconds=5, monotonic=clock,
    )
    breaker.record_failure("evidence.example.org")
    with __import__("pytest").raises(HostCircuitOpen):
        breaker.before_attempt("evidence.example.org")

    clock.now += 5
    breaker.before_attempt("evidence.example.org")
    assert breaker.snapshot()["hosts"]["evidence.example.org"]["state"] == "HALF_OPEN_PROBE_IN_FLIGHT"
    with __import__("pytest").raises(HostCircuitOpen):
        breaker.before_attempt("evidence.example.org")

    breaker.record_success("evidence.example.org")
    assert breaker.snapshot()["hosts"]["evidence.example.org"]["state"] == "CLOSED"
    breaker.before_attempt("evidence.example.org")


def test_half_open_retryable_failure_reopens_circuit():
    clock = Clock()
    breaker = HostCircuitBreaker(
        failure_threshold=1, reset_timeout_seconds=7, monotonic=clock,
    )
    breaker.record_failure("evidence.example.org")
    clock.now += 7
    breaker.before_attempt("evidence.example.org")
    breaker.record_failure("evidence.example.org")
    snapshot = breaker.snapshot()["hosts"]["evidence.example.org"]
    assert snapshot["state"] == "OPEN"
    assert snapshot["cooldown_remaining_seconds"] == 7


def test_neutral_failure_releases_probe_without_resetting_failure_history():
    clock = Clock()
    breaker = HostCircuitBreaker(
        failure_threshold=2, reset_timeout_seconds=5, monotonic=clock,
    )
    breaker.record_failure("evidence.example.org")
    breaker.record_failure("evidence.example.org")
    clock.now += 5
    breaker.before_attempt("evidence.example.org")
    breaker.record_neutral("evidence.example.org")
    assert breaker.snapshot()["hosts"]["evidence.example.org"]["state"] == "HALF_OPEN"
    breaker.before_attempt("evidence.example.org")
