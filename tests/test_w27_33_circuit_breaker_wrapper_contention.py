from __future__ import annotations

import threading
import time

from imia.w27_31_host_circuit_breaker import (
    HostCircuitBreaker,
    acquire_evidence_batch_with_circuit_breaker,
)


class Clock:
    def __init__(self, value: float = 100.0) -> None:
        self.value = value
        self._lock = threading.Lock()

    def __call__(self) -> float:
        with self._lock:
            return self.value

    def advance(self, seconds: float) -> None:
        with self._lock:
            self.value += seconds


class Response:
    status = 200

    def __init__(self) -> None:
        self.headers = [
            ("Content-Type", "text/plain"),
            ("Content-Length", "8"),
        ]
        self.body = b"evidence"
        self.offset = 0

    def getheaders(self):
        return self.headers

    def read(self, size: int) -> bytes:
        chunk = self.body[self.offset : self.offset + size]
        self.offset += len(chunk)
        return chunk


class Connection:
    def __init__(self) -> None:
        self.response = Response()

    def request(self, *args, **kwargs) -> None:
        pass

    def getresponse(self) -> Response:
        return self.response

    def close(self) -> None:
        pass


def test_wrapper_admits_exactly_one_concurrent_half_open_network_probe() -> None:
    host = "evidence.example.org"
    clock = Clock()
    breaker = HostCircuitBreaker(
        failure_threshold=1,
        reset_timeout_seconds=10,
        monotonic=clock,
    )
    breaker.record_failure(host)
    clock.advance(10)

    contenders = 12
    start = threading.Barrier(contenders)
    probe_entered = threading.Event()
    release_probe = threading.Event()
    condition = threading.Condition()
    completed = 0
    factory_calls = 0
    results = []
    errors = []

    def connection_factory(hostname: str, pin: str, timeout: float) -> Connection:
        nonlocal factory_calls
        with condition:
            factory_calls += 1
        probe_entered.set()
        if not release_probe.wait(timeout=5):
            raise TimeoutError("test probe release timed out")
        return Connection()

    def contend() -> None:
        nonlocal completed
        try:
            start.wait(timeout=5)
            result = acquire_evidence_batch_with_circuit_breaker(
                requests=[{
                    "evidence_ref": "paper-1",
                    "requested_url": f"https://{host}/paper.txt",
                    "resolved_addresses": ["8.8.8.8"],
                }],
                allowed_hosts=[host],
                connection_factory=connection_factory,
                circuit_breaker=breaker,
                sleep=lambda _: None,
            )
            with condition:
                results.append(result)
        except BaseException as exc:
            with condition:
                errors.append(exc)
        finally:
            with condition:
                completed += 1
                condition.notify_all()

    threads = [threading.Thread(target=contend) for _ in range(contenders)]
    for thread in threads:
        thread.start()

    assert probe_entered.wait(timeout=5), "no half-open caller reached the connection factory"

    # Keep the admitted probe in flight while every other caller encounters
    # the shared HALF_OPEN_PROBE_IN_FLIGHT state.
    deadline = time.monotonic() + 5
    with condition:
        while completed < contenders - 1:
            remaining = deadline - time.monotonic()
            assert remaining > 0, "competing callers did not finish while probe was held"
            condition.wait(timeout=remaining)

    release_probe.set()
    for thread in threads:
        thread.join(timeout=5)

    assert all(not thread.is_alive() for thread in threads)
    assert errors == []
    assert factory_calls == 1
    assert len(results) == contenders
    assert sum(result["valid"] is True for result in results) == 1
    assert sum(result["valid"] is False for result in results) == contenders - 1
    assert breaker.snapshot()["hosts"][host]["state"] == "CLOSED"
