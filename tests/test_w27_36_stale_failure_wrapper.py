from __future__ import annotations

import threading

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
    status = 503
    headers = [("Content-Type", "text/plain"), ("Content-Length", "9")]

    def __init__(self):
        self._offset = 0
        self._body = b"unhealthy"

    def getheaders(self):
        return self.headers

    def read(self, size):
        chunk = self._body[self._offset:self._offset + size]
        self._offset += len(chunk)
        return chunk


class _BlockingConnection:
    def __init__(self, entered: threading.Event, release: threading.Event):
        self._entered = entered
        self._release = release

    def request(self, *args, **kwargs):
        pass

    def getresponse(self):
        self._entered.set()
        if not self._release.wait(timeout=5):
            raise TimeoutError("test did not release the in-flight response")
        return _Response()

    def close(self):
        pass


def test_late_wrapper_503_cannot_extend_newer_open_cooldown():
    host = "evidence.example.org"
    entered = threading.Event()
    release = threading.Event()
    clock = _Clock()
    breaker = HostCircuitBreaker(
        failure_threshold=1,
        reset_timeout_seconds=30,
        monotonic=clock,
    )
    outcomes = []

    def factory(requested_host, pin, timeout):
        assert requested_host == host
        return _BlockingConnection(entered, release)

    def acquire():
        outcomes.append(
            acquire_evidence_batch_with_circuit_breaker(
                requests=[{
                    "evidence_ref": "paper-1",
                    "requested_url": f"https://{host}/paper.txt",
                    "resolved_addresses": ["8.8.8.8"],
                }],
                allowed_hosts=[host],
                connection_factory=factory,
                circuit_breaker=breaker,
                maximum_attempts=1,
                sleep=lambda _: None,
            )
        )

    worker = threading.Thread(target=acquire)
    worker.start()
    try:
        assert entered.wait(timeout=5), "request did not reach its in-flight response"
        # The wrapper admitted this request in generation 0. A newer failure
        # opens the breaker and advances its generation while the request waits.
        breaker.record_failure(host, generation=0)
        assert breaker.snapshot()["hosts"][host]["state"] == "OPEN"
        clock.now += 4
    finally:
        release.set()
        worker.join(timeout=5)

    assert not worker.is_alive(), "acquisition worker did not finish"
    assert len(outcomes) == 1
    assert outcomes[0]["valid"] is False
    snapshot = breaker.snapshot()["hosts"][host]
    assert snapshot["state"] == "OPEN"
    assert snapshot["cooldown_remaining_seconds"] == 26
