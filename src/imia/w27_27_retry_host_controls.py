"""W27.27 bounded transient retries and per-host request governance.

Retries apply only to idempotent GET transport failures and selected transient
HTTP statuses. Destination authorization and pinned-IP selection remain owned
by W27.24 and are never repeated through DNS.
"""
from __future__ import annotations

import http.client
import math
import socket
import ssl
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from imia.w27_24_pinned_evidence_transport import AcquisitionInterrupted, acquire_evidence_batch

RETRYABLE_HTTP_STATUSES = frozenset({429, 500, 502, 503, 504})


def _retry_after_delta_seconds(response: Any) -> tuple[bool, float | None]:
    """Return (header_present, numeric_delta_seconds); ignore HTTP-date forms."""
    value = None
    getter = getattr(response, "getheader", None)
    if callable(getter):
        value = getter("Retry-After")
    if value is None:
        headers_getter = getattr(response, "getheaders", None)
        if callable(headers_getter):
            for name, header_value in headers_getter():
                if str(name).lower() == "retry-after":
                    value = header_value
                    break
    if value is None:
        return False, None
    try:
        parsed = float(str(value).strip())
    except (TypeError, ValueError):
        return True, None
    if not math.isfinite(parsed) or parsed < 0:
        return True, None
    return True, parsed


_RETRYABLE_EXCEPTIONS = (
    TimeoutError,
    socket.timeout,
    ConnectionResetError,
    ConnectionAbortedError,
    BrokenPipeError,
)


class HostLimitExceeded(OSError):
    """Raised when a host exceeds its configured attempt budget."""


class HostRequestGovernor:
    """Thread-safe per-host attempt, concurrency, and start-rate limits.

    Share one instance across concurrent callers to enforce limits across
    batches in this process. This is not a distributed or cross-process limit.
    """

    def __init__(
        self,
        *,
        maximum_attempts_per_host: int = 16,
        maximum_concurrent_per_host: int = 1,
        minimum_interval_seconds: float = 0.0,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if isinstance(maximum_attempts_per_host, bool) or not isinstance(maximum_attempts_per_host, int) or maximum_attempts_per_host < 1:
            raise ValueError("maximum_attempts_per_host must be a positive integer")
        if isinstance(maximum_concurrent_per_host, bool) or not isinstance(maximum_concurrent_per_host, int) or maximum_concurrent_per_host < 1:
            raise ValueError("maximum_concurrent_per_host must be a positive integer")
        if isinstance(minimum_interval_seconds, bool) or not isinstance(minimum_interval_seconds, (int, float)) or minimum_interval_seconds < 0:
            raise ValueError("minimum_interval_seconds must be non-negative")
        self.maximum_attempts_per_host = maximum_attempts_per_host
        self.minimum_interval_seconds = float(minimum_interval_seconds)
        self._monotonic, self._sleep = monotonic, sleep
        self._lock = threading.Lock()
        self._counts: dict[str, int] = {}
        self._next_start: dict[str, float] = {}
        self._semaphores: dict[str, threading.BoundedSemaphore] = {}
        self._maximum_concurrent = maximum_concurrent_per_host

    def acquire_slot(
        self,
        host: str,
        *,
        control_check: Callable[[], str | None] | None = None,
        wait_poll_seconds: float = 0.05,
    ) -> Callable[[], None]:
        """Acquire a host slot while polling cooperative stop controls.

        Timed polling bounds cancellation detection latency while queued; it
        does not interrupt a thread blocked inside unrelated socket I/O.
        """
        if isinstance(wait_poll_seconds, bool) or not isinstance(wait_poll_seconds, (int, float)) or wait_poll_seconds <= 0:
            raise ValueError("wait_poll_seconds must be positive")
        with self._lock:
            semaphore = self._semaphores.setdefault(
                host, threading.BoundedSemaphore(self._maximum_concurrent)
            )
        while True:
            if control_check is not None:
                reason = control_check()
                if reason:
                    raise AcquisitionInterrupted(reason)
            if semaphore.acquire(timeout=float(wait_poll_seconds)):
                break
        try:
            if control_check is not None:
                reason = control_check()
                if reason:
                    raise AcquisitionInterrupted(reason)
        except BaseException:
            # Cancellation and callback failures must not leak a host slot.
            semaphore.release()
            raise
        released = False

        def release() -> None:
            nonlocal released
            if not released:
                released = True
                semaphore.release()

        return release

    def before_attempt(
        self,
        host: str,
        *,
        control_check: Callable[[], str | None] | None = None,
        wait_poll_seconds: float = 0.05,
    ) -> None:
        if isinstance(wait_poll_seconds, bool) or not isinstance(wait_poll_seconds, (int, float)) or wait_poll_seconds <= 0:
            raise ValueError("wait_poll_seconds must be positive")
        with self._lock:
            count = self._counts.get(host, 0)
            if count >= self.maximum_attempts_per_host:
                raise HostLimitExceeded("per-host attempt budget exhausted")
            self._counts[host] = count + 1
            now = self._monotonic()
            start = max(now, self._next_start.get(host, now))
            self._next_start[host] = start + self.minimum_interval_seconds
        # Poll during rate-limit waits rather than sleeping for the full
        # interval. The reservation is counted against the attempt budget.
        while True:
            if control_check is not None:
                reason = control_check()
                if reason:
                    raise AcquisitionInterrupted(reason)
            remaining = start - self._monotonic()
            if remaining <= 0:
                break
            self._sleep(min(float(wait_poll_seconds), remaining))
        if control_check is not None:
            reason = control_check()
            if reason:
                raise AcquisitionInterrupted(reason)


class _RetryingPinnedConnection:
    """Connection facade; each retry reuses the exact authorized host and IP."""

    def __init__(
        self,
        host: str,
        pinned_ip: str,
        timeout: float,
        *,
        connection_factory: Callable[[str, str, float], Any],
        governor: HostRequestGovernor,
        maximum_attempts: int,
        initial_backoff_seconds: float,
        maximum_backoff_seconds: float,
        sleep: Callable[[float], None],
        control_check: Callable[[], str | None] | None = None,
    ) -> None:
        self.host, self.pinned_ip, self.timeout = host, pinned_ip, timeout
        self._factory, self._governor = connection_factory, governor
        self._maximum_attempts = maximum_attempts
        self._initial_backoff = initial_backoff_seconds
        self._maximum_backoff = maximum_backoff_seconds
        self._sleep = sleep
        self._control_check = control_check
        self._active = None
        self._release_slot = None
        self._request_args = None
        self._closed = False

    def request(self, method: str, target: str, headers: Mapping[str, str]) -> None:
        if method != "GET":
            raise ValueError("W27.27 retries are restricted to idempotent GET")
        self._request_args = (method, target, headers)

    def getresponse(self):
        if self._request_args is None:
            raise ValueError("request must be called before getresponse")
        self._release_slot = self._governor.acquire_slot(self.host, control_check=self._control_check)
        last_error = None
        for attempt in range(self._maximum_attempts):
            self._governor.before_attempt(self.host, control_check=self._control_check)
            connection = None
            try:
                if self._control_check is not None:
                    reason = self._control_check()
                    if reason:
                        raise AcquisitionInterrupted(reason)
                connection = self._factory(self.host, self.pinned_ip, self.timeout)
                self._active = connection
                connection.request(*self._request_args)
                response = connection.getresponse()
                if response.status in RETRYABLE_HTTP_STATUSES and attempt + 1 < self._maximum_attempts:
                    header_present, retry_after = _retry_after_delta_seconds(response)
                    # Never retry earlier than a numeric server delay. If that
                    # delay exceeds our configured cap, return the response so
                    # the transport rejects it instead of violating the hint.
                    if header_present and retry_after is not None and retry_after > self._maximum_backoff:
                        return response
                    exponential = min(self._initial_backoff * (2 ** attempt), self._maximum_backoff)
                    delay = max(exponential, retry_after or 0.0)
                    close_response = getattr(response, "close", None)
                    if callable(close_response):
                        close_response()
                    connection.close()
                    self._active = None
                    self._sleep(delay)
                    continue
                return response
            except ssl.SSLError:
                if connection is not None:
                    connection.close()
                self._active = None
                raise
            except _RETRYABLE_EXCEPTIONS as exc:
                last_error = exc
                if connection is not None:
                    connection.close()
                self._active = None
                if attempt + 1 >= self._maximum_attempts:
                    raise
                self._sleep(min(self._initial_backoff * (2 ** attempt), self._maximum_backoff))
            except (http.client.HTTPException, ValueError):
                if connection is not None:
                    connection.close()
                self._active = None
                raise
        if last_error is not None:
            raise last_error
        raise OSError("retry attempts exhausted")

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            if self._active is not None:
                self._active.close()
        finally:
            if self._release_slot is not None:
                self._release_slot()


def acquire_evidence_batch_with_controls(
    *,
    requests: Sequence[Mapping[str, Any]],
    allowed_hosts: Sequence[str],
    connection_factory: Callable[[str, str, float], Any],
    maximum_attempts: int = 3,
    maximum_attempts_per_host: int = 16,
    maximum_concurrent_per_host: int = 1,
    minimum_interval_seconds: float = 0.0,
    initial_backoff_seconds: float = 0.1,
    maximum_backoff_seconds: float = 2.0,
    governor: HostRequestGovernor | None = None,
    sleep: Callable[[float], None] = time.sleep,
    control_check: Callable[[], str | None] | None = None,
    **transport_options: Any,
) -> dict[str, Any]:
    """Run W27.24 with bounded retry and shared per-host governance controls."""
    for name, value in (
        ("maximum_attempts", maximum_attempts),
        ("maximum_attempts_per_host", maximum_attempts_per_host),
        ("maximum_concurrent_per_host", maximum_concurrent_per_host),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            return _reject_control(name + " must be a positive integer")
    if isinstance(initial_backoff_seconds, bool) or not isinstance(initial_backoff_seconds, (int, float)) or initial_backoff_seconds < 0:
        return _reject_control("initial_backoff_seconds must be non-negative")
    if isinstance(maximum_backoff_seconds, bool) or not isinstance(maximum_backoff_seconds, (int, float)) or maximum_backoff_seconds < 0:
        return _reject_control("maximum_backoff_seconds must be non-negative")
    if maximum_backoff_seconds < initial_backoff_seconds:
        return _reject_control("maximum_backoff_seconds must be at least initial_backoff_seconds")

    active_governor = governor or HostRequestGovernor(
        maximum_attempts_per_host=maximum_attempts_per_host,
        maximum_concurrent_per_host=maximum_concurrent_per_host,
        minimum_interval_seconds=minimum_interval_seconds,
        sleep=sleep,
    )

    def factory(host: str, pin: str, timeout: float):
        return _RetryingPinnedConnection(
            host, pin, timeout, connection_factory=connection_factory,
            governor=active_governor, maximum_attempts=maximum_attempts,
            initial_backoff_seconds=float(initial_backoff_seconds),
            maximum_backoff_seconds=float(maximum_backoff_seconds), sleep=sleep,
            control_check=control_check,
        )

    result = acquire_evidence_batch(
        requests=requests, allowed_hosts=allowed_hosts,
        connection_factory=factory, control_check=control_check, **transport_options,
    )
    result["retry_policy"] = {
        "maximum_attempts_per_pin": maximum_attempts,
        "retryable_http_statuses": sorted(RETRYABLE_HTTP_STATUSES),
        "retryable_exception_classes": [x.__name__ for x in _RETRYABLE_EXCEPTIONS],
        "tls_errors_retried": False,
        "policy_or_redirect_failures_retried": False,
        "dns_re_resolution_on_retry": False,
        "pinned_ip_reused_on_retry": True,
    }
    result["host_governance"] = {
        "maximum_attempts_per_host": active_governor.maximum_attempts_per_host,
        "maximum_concurrent_per_host": maximum_concurrent_per_host,
        "minimum_interval_seconds": float(minimum_interval_seconds),
        "scope": "shared_governor_instance_within_one_process",
        "distributed_enforcement": False,
    }
    return result


def _reject_control(reason: str) -> dict[str, Any]:
    return {
        "schema": "imia.w27-27-bounded-retry-host-controls.v1",
        "valid": False,
        "accepted": False,
        "acquisition_records": [],
        "audit_summary": [],
        "rejected_requests": [{"index": "-1", "reason": reason}],
        "network_access_performed": False,
        "dns_lookup_performed": False,
    }
