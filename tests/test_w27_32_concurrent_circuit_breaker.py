from __future__ import annotations

import threading

import pytest

from imia.w27_31_host_circuit_breaker import HostCircuitBreaker, HostCircuitOpen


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


def opened_breaker(clock: Clock, host: str = "evidence.example.org") -> HostCircuitBreaker:
    breaker = HostCircuitBreaker(
        failure_threshold=1,
        reset_timeout_seconds=10,
        monotonic=clock,
    )
    breaker.record_failure(host)
    clock.advance(10)
    return breaker


def test_only_one_simultaneous_half_open_probe_is_admitted() -> None:
    clock = Clock()
    breaker = opened_breaker(clock)
    contenders = 24
    start = threading.Barrier(contenders)
    outcomes: list[str] = []
    outcomes_lock = threading.Lock()

    def contend() -> None:
        start.wait(timeout=3)
        try:
            breaker.before_attempt("evidence.example.org")
            outcome = "admitted"
        except HostCircuitOpen:
            outcome = "rejected"
        with outcomes_lock:
            outcomes.append(outcome)

    threads = [threading.Thread(target=contend) for _ in range(contenders)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)

    assert all(not thread.is_alive() for thread in threads)
    assert outcomes.count("admitted") == 1
    assert outcomes.count("rejected") == contenders - 1
    snapshot = breaker.snapshot()["hosts"]["evidence.example.org"]
    assert snapshot["state"] == "HALF_OPEN_PROBE_IN_FLIGHT"


def test_open_state_is_isolated_per_host() -> None:
    clock = Clock()
    breaker = HostCircuitBreaker(
        failure_threshold=1,
        reset_timeout_seconds=10,
        monotonic=clock,
    )
    breaker.record_failure("one.example.org")
    clock.advance(1)

    with pytest.raises(HostCircuitOpen):
        breaker.before_attempt("one.example.org")

    breaker.before_attempt("two.example.org")
    snapshot = breaker.snapshot()["hosts"]
    assert snapshot["one.example.org"]["state"] == "OPEN"
    assert snapshot["two.example.org"]["state"] == "CLOSED"


def test_probe_admission_occurs_at_exact_cooldown_boundary() -> None:
    clock = Clock()
    breaker = opened_breaker(clock)
    breaker.before_attempt("evidence.example.org")
    assert breaker.snapshot()["hosts"]["evidence.example.org"]["state"] == "HALF_OPEN_PROBE_IN_FLIGHT"


def test_concurrent_snapshot_and_state_transitions_remain_consistent() -> None:
    clock = Clock()
    breaker = HostCircuitBreaker(
        failure_threshold=3,
        reset_timeout_seconds=5,
        monotonic=clock,
    )
    errors: list[BaseException] = []
    stop = threading.Event()

    def observe() -> None:
        try:
            while not stop.is_set():
                snapshot = breaker.snapshot()
                assert snapshot["schema"] == "imia.w27-31-host-circuit-breaker.v1"
                assert isinstance(snapshot["hosts"], dict)
        except BaseException as exc:
            errors.append(exc)

    observer = threading.Thread(target=observe)
    observer.start()
    try:
        for _ in range(20):
            breaker.record_failure("evidence.example.org")
            breaker.record_neutral("evidence.example.org")
            breaker.snapshot()
            breaker.record_success("evidence.example.org")
    finally:
        stop.set()
        observer.join(timeout=3)

    assert not observer.is_alive()
    assert errors == []
    assert breaker.snapshot()["hosts"]["evidence.example.org"]["state"] == "CLOSED"
