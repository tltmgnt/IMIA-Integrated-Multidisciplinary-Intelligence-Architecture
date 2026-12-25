"""W27.31 process-local per-host circuit breaker for governed evidence retries."""
from __future__ import annotations

import threading
import time
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from imia.w27_27_retry_host_controls import (
    RETRYABLE_HTTP_STATUSES,
    _RETRYABLE_EXCEPTIONS,
    acquire_evidence_batch_with_controls,
)

SCHEMA = "imia.w27-31-host-circuit-breaker.v1"


class HostCircuitOpen(OSError):
    """Raised when a host circuit is open or its half-open probe is occupied."""


class HostCircuitBreaker:
    """Thread-safe closed/open/half-open breaker keyed by normalized host.

    The breaker is process-local. It does not sleep while open: callers fail
    closed immediately, and exactly one caller may probe after cooldown.
    """

    def __init__(
        self,
        *,
        failure_threshold: int = 5,
        reset_timeout_seconds: float = 30.0,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        if isinstance(failure_threshold, bool) or not isinstance(failure_threshold, int) or failure_threshold < 1:
            raise ValueError("failure_threshold must be a positive integer")
        if isinstance(reset_timeout_seconds, bool) or not isinstance(reset_timeout_seconds, (int, float)) or reset_timeout_seconds <= 0:
            raise ValueError("reset_timeout_seconds must be positive")
        self.failure_threshold = failure_threshold
        self.reset_timeout_seconds = float(reset_timeout_seconds)
        self._monotonic = monotonic
        self._lock = threading.Lock()
        self._states: dict[str, dict[str, Any]] = {}

    def _state(self, host: str) -> dict[str, Any]:
        return self._states.setdefault(
            host,
            {"consecutive_failures": 0, "opened_until": None, "probe_in_flight": False, "generation": 0},
        )

    def before_attempt(self, host: str) -> int:
        with self._lock:
            state = self._state(host)
            opened_until = state["opened_until"]
            if opened_until is None:
                return state["generation"]
            now = self._monotonic()
            if now < opened_until:
                raise HostCircuitOpen("per-host circuit is open")
            if state["probe_in_flight"]:
                raise HostCircuitOpen("per-host half-open probe is already in flight")
            state["probe_in_flight"] = True
            return state["generation"]

    def record_success(self, host: str, generation: int | None = None) -> None:
        with self._lock:
            state = self._state(host)
            if generation is not None and generation != state["generation"]:
                return
            state["consecutive_failures"] = 0
            state["opened_until"] = None
            state["probe_in_flight"] = False
            state["generation"] += 1

    def record_failure(self, host: str, generation: int | None = None) -> None:
        with self._lock:
            state = self._state(host)
            if generation is not None and generation != state["generation"]:
                return
            state["consecutive_failures"] += 1
            state["probe_in_flight"] = False
            if state["consecutive_failures"] >= self.failure_threshold:
                state["opened_until"] = self._monotonic() + self.reset_timeout_seconds
                state["generation"] += 1

    def record_neutral(self, host: str, generation: int | None = None) -> None:
        """Release a half-open probe without counting a non-availability fault."""
        with self._lock:
            state = self._state(host)
            if generation is not None and generation != state["generation"]:
                return
            state["probe_in_flight"] = False

    def snapshot(self) -> dict[str, Any]:
        now = self._monotonic()
        with self._lock:
            hosts = {}
            for host, state in sorted(self._states.items()):
                opened_until = state["opened_until"]
                if opened_until is None:
                    status = "CLOSED"
                    remaining = 0.0
                elif now < opened_until:
                    status = "OPEN"
                    remaining = opened_until - now
                elif state["probe_in_flight"]:
                    status = "HALF_OPEN_PROBE_IN_FLIGHT"
                    remaining = 0.0
                else:
                    status = "HALF_OPEN"
                    remaining = 0.0
                hosts[host] = {
                    "state": status,
                    "consecutive_failures": state["consecutive_failures"],
                    "cooldown_remaining_seconds": round(max(0.0, remaining), 9),
                }
        return {
            "schema": SCHEMA,
            "failure_threshold": self.failure_threshold,
            "reset_timeout_seconds": self.reset_timeout_seconds,
            "scope": "shared_breaker_instance_within_one_process",
            "distributed_enforcement": False,
            "hosts": hosts,
        }


class _CircuitObservedResponse:
    """Defer breaker success until the complete response body reaches EOF."""

    def __init__(self, inner: Any, host: str, breaker: HostCircuitBreaker, generation: int):
        self._inner, self._host, self._breaker = inner, host, breaker
        self._generation = generation
        self._finished = False

    @property
    def status(self) -> Any:
        return self._inner.status

    def getheaders(self) -> Any:
        return self._inner.getheaders()

    def read(self, *args: Any, **kwargs: Any) -> Any:
        try:
            chunk = self._inner.read(*args, **kwargs)
        except _RETRYABLE_EXCEPTIONS:
            self._finish("failure")
            raise
        except BaseException:
            self._finish("neutral")
            raise
        if not chunk:
            self._finish("success")
        return chunk

    def _finish(self, outcome: str) -> None:
        if self._finished:
            return
        self._finished = True
        if outcome == "success":
            self._breaker.record_success(self._host, self._generation)
        elif outcome == "failure":
            self._breaker.record_failure(self._host, self._generation)
        else:
            self._breaker.record_neutral(self._host, self._generation)

    def abandon(self) -> None:
        """Release an unfinished probe neutrally when the caller stops reading."""
        self._finish("neutral")


class _CircuitObservedConnection:
    def __init__(self, inner: Any, host: str, breaker: HostCircuitBreaker, generation: int):
        self._inner, self._host, self._breaker = inner, host, breaker
        self._generation = generation
        self._observed_response: _CircuitObservedResponse | None = None

    def request(self, *args: Any, **kwargs: Any) -> Any:
        try:
            return self._inner.request(*args, **kwargs)
        except _RETRYABLE_EXCEPTIONS:
            self._breaker.record_failure(self._host, self._generation)
            raise
        except BaseException:
            self._breaker.record_neutral(self._host, self._generation)
            raise

    def getresponse(self) -> Any:
        try:
            response = self._inner.getresponse()
        except _RETRYABLE_EXCEPTIONS:
            self._breaker.record_failure(self._host, self._generation)
            raise
        except BaseException:
            self._breaker.record_neutral(self._host, self._generation)
            raise
        status = getattr(response, "status", None)
        if status in RETRYABLE_HTTP_STATUSES:
            self._breaker.record_failure(self._host, self._generation)
            return response
        if status == 200:
            self._observed_response = _CircuitObservedResponse(
                response, self._host, self._breaker, self._generation
            )
            return self._observed_response
        self._breaker.record_neutral(self._host, self._generation)
        return response

    def close(self) -> None:
        if self._observed_response is not None:
            self._observed_response.abandon()
        self._inner.close()


def acquire_evidence_batch_with_circuit_breaker(
    *,
    requests: Sequence[Mapping[str, Any]],
    allowed_hosts: Sequence[str],
    connection_factory: Callable[[str, str, float], Any],
    circuit_breaker: HostCircuitBreaker | None = None,
    failure_threshold: int = 5,
    reset_timeout_seconds: float = 30.0,
    monotonic: Callable[[], float] = time.monotonic,
    **controls: Any,
) -> dict[str, Any]:
    """Compose W27.27 retries with an optional reusable per-host circuit breaker."""
    breaker = circuit_breaker or HostCircuitBreaker(
        failure_threshold=failure_threshold,
        reset_timeout_seconds=reset_timeout_seconds,
        monotonic=monotonic,
    )

    def guarded_factory(host: str, pin: str, timeout: float) -> _CircuitObservedConnection:
        generation = breaker.before_attempt(host)
        try:
            inner = connection_factory(host, pin, timeout)
        except _RETRYABLE_EXCEPTIONS:
            breaker.record_failure(host, generation)
            raise
        except BaseException:
            breaker.record_neutral(host, generation)
            raise
        return _CircuitObservedConnection(inner, host, breaker, generation)

    result = acquire_evidence_batch_with_controls(
        requests=requests,
        allowed_hosts=allowed_hosts,
        connection_factory=guarded_factory,
        **controls,
    )
    result["circuit_breaker"] = breaker.snapshot()
    result["circuit_breaker"]["enabled"] = True
    return result
